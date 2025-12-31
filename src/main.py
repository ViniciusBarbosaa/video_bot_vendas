import warnings
from telegram.warnings import PTBUserWarning
warnings.filterwarnings("ignore", category=PTBUserWarning)

from telegram.ext import ApplicationBuilder, ContextTypes
from src.config import TOKEN
from src.services.json_db import JsonStorage
from src.handlers.catalog import setup_catalog_handlers
from src.handlers.admin import setup_admin_handlers
from telegram import BotCommand, Update
import logging


logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)


async def post_init(application):
    commands = [
        BotCommand("start", "💎 Menu Principal"),
        BotCommand("catalogo", "🛍️ Ver Coleções"),
        BotCommand("carrinho", "🛒 Meu Carrinho")
    ]
    await application.bot.set_my_commands(commands)

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Loga o erro e avisa que algo deu errado"""
    logging.error(msg="Exceção capturada:", exc_info=context.error)
    
    if isinstance(update, Update) and update.effective_message:
        await update.effective_message.reply_text("❌ Ocorreu um erro interno.")

def main():
    storage = JsonStorage("data/database.json")
    
    app = ApplicationBuilder().token(TOKEN).post_init(post_init).build()
    

    cat_h = setup_catalog_handlers(storage)

    app.add_handler(cat_h["start"])
    app.add_handler(cat_h["catalogo_cmd"])
    app.add_handler(cat_h["main_menu_callback"])
    app.add_handler(cat_h["open_catalogo"])
    app.add_handler(cat_h["show_products"])

    # Video 2
    admin_h = setup_admin_handlers(storage)

    app.add_handler(admin_h["conv"])
    app.add_handler(admin_h["panel"])

    app.add_handler(cat_h["add_to_cart"])
    app.add_handler(cat_h["ver_carrinho_cmd"])
    app.add_handler(cat_h["ver_carrinho_btn"])
    app.add_handler(cat_h["clear_cart"])

    # Video 2

    # Video 3

    app.add_handler(cat_h["suporte"])

    app.add_handler(admin_h["list"])   
    app.add_handler(admin_h["select_del"])
    app.add_handler(admin_h["exec_del"])

    app.add_handler(cat_h["checkout_handler"])

    # Video 3


    print("🚀 Bot de Bijuterias Iniciado com Sucesso!")
    app.add_error_handler(error_handler)
    app.run_polling()

if __name__ == "__main__":
    main()