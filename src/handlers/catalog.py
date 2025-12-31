from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes, 
    CallbackQueryHandler, 
    CommandHandler, 
    MessageHandler,
    ConversationHandler,
    filters            
)
import urllib.request
import json


CEP, NUMERO, PAGAMENTO = range(20, 23)


def setup_catalog_handlers(storage):
    
    async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando inicial /start - Menu Principal"""
        user_id = update.effective_user.id
        nome = update.effective_user.first_name
        
        keyboard = [
            [InlineKeyboardButton("🛍️ Ver Catálogo", callback_data="main_catalogo")],
            [InlineKeyboardButton("🛒 Meu Carrinho", callback_data="ver_carrinho")],
            [InlineKeyboardButton("📞 Suporte", callback_data="suporte_config")]
        ]
        

        if storage.is_admin(user_id):
            keyboard.append([InlineKeyboardButton("⚙️ Painel Administrativo", callback_data="admin_painel")])
            texto = f"Olá, Administrador {nome}! 🛠\nO que deseja gerenciar hoje?"
        else:
            texto = f"Olá, {nome}! Bem-vinda à nossa loja de Bijuterias. ✨"

        reply_markup = InlineKeyboardMarkup(keyboard)
        

        if update.message:
            await update.message.reply_text(texto, reply_markup=reply_markup)
        elif update.callback_query:
            await update.callback_query.answer()
            await update.callback_query.edit_message_text(texto, reply_markup=reply_markup)


    async def show_categories(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Menu de categorias (Funciona para /catalogo e para botões)"""
        
        texto = "Escolha uma categoria para explorar nossas joias:"

        keyboard = [
            [InlineKeyboardButton("✨ Novidades", callback_data="cat_Novidades")],
            [InlineKeyboardButton("📿 Colares", callback_data="cat_Colar"),InlineKeyboardButton("💍 Anéis", callback_data="cat_Anel")],
            [InlineKeyboardButton("🛒 Meu Carrinho", callback_data="ver_carrinho")],
            [InlineKeyboardButton("⬅️ Voltar ao Menu", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        if update.message:
            await update.message.reply_text(texto, reply_markup=reply_markup)
        elif update.callback_query:
            await update.callback_query.answer()
            await update.callback_query.edit_message_text(texto, reply_markup=reply_markup)


    async def show_products_by_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Lista os produtos da categoria selecionada"""
        query = update.callback_query
        await query.answer()
        
        categoria_selecionada = query.data.replace("cat_", "")
        
        todos_produtos = storage.get_all_products()
        
        produtos = [
            p for p in todos_produtos 
            if isinstance(p.get('categoria'), list) and categoria_selecionada in p['categoria']
        ]

        if not produtos:
            keyboard = [[InlineKeyboardButton("⬅️ Voltar", callback_data="main_catalogo")]]
            await query.edit_message_text(
                text=f"No momento não temos itens em **{categoria_selecionada}**. \nFique atento às novidades!",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
            return

        await query.message.reply_text(f"Exibindo {categoria_selecionada}:")

        for prod in produtos:
            caption = (
                f"✨ **{prod['nome']}**\n"
                f"━━━━━━━━━━━━━━━\n"
                f"📝 {prod['descricao']}\n\n"
                f"💰 **Preço:** R$ {prod['preco']:.2f}\n"
            )
            
            keyboard = [
                [InlineKeyboardButton("🛒 Adicionar ao Carrinho", callback_data=f"add_cart_{prod['id']}")]
            ]
            
            await context.bot.send_photo(
                chat_id=query.message.chat_id,
                photo=prod['imagem_id'],
                caption=caption,
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )

    
    async def add_cart_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user_id = update.effective_user.id
        
        product_id = int(query.data.replace("add_cart_", ""))
        
        storage.add_to_cart(user_id, product_id)
        
        produto = next((p for p in storage.get_all_products() if p['id'] == product_id), None)
        nome_prod = produto['nome'] if produto else "Produto"

        await query.answer(f"✅ {nome_prod} adicionado ao carrinho!", show_alert=False)

    async def view_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Exibe o resumo do carrinho com itens e total"""
        query = update.callback_query
        user_id = update.effective_user.id
        
        if query:
            await query.answer()

        itens = storage.get_cart_items(user_id)
        
        if not itens:
            texto_vazio = "🛒 **O seu carrinho está vazio.**\nQue tal dar uma olhada nas nossas novidades?"
            keyboard = [[InlineKeyboardButton("🛍️ Abrir Catálogo", callback_data="main_catalogo")]]
            
            if query:
                await query.edit_message_text(texto_vazio, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
            else:
                await update.message.reply_text(texto_vazio, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
            return

        resumo = "🛒 **O seu Carrinho:**\n\n"
        total = 0
        for i, item in enumerate(itens, 1):
            resumo += f"{i}. {item['nome']} — R$ {item['preco']:.2f}\n"
            total += item['preco']
        
        resumo += f"\n━━━━━━━━━━━━━━━\n💰 **Total: R$ {total:.2f}**"

        keyboard = [
            [InlineKeyboardButton("✅ Finalizar Pedido", callback_data="checkout")],
            [InlineKeyboardButton("🗑️ Limpar Carrinho", callback_data="clear_cart")],
            [InlineKeyboardButton("⬅️ Voltar ao Menu", callback_data="main_menu")]
        ]

        if query:
            await query.edit_message_text(resumo, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
        else:
            await update.message.reply_text(resumo, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    async def clear_cart_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user_id = update.effective_user.id
        
        storage.clear_cart(user_id)
        await query.answer("🗑️ Carrinho esvaziado!")

        await view_cart(update, context)


    async def suporte_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        texto_suporte = (
            "✨ **Atendimento Personalizado** ✨\n\n"
            "Tens alguma dúvida sobre uma peça ou queres encomendar algo exclusivo?\n\n"
            "Estou disponível para te ajudar! Clica no botão abaixo para falar comigo diretamente no Telegram."
        )

        keyboard = [
            [InlineKeyboardButton("👤 Falar no Telegram", url="https://t.me/ViniciusBarbosaSr")],
            [InlineKeyboardButton("⬅️ Voltar ao Menu", callback_data="main_menu")]
        ]
        
        await query.edit_message_text(
            text=texto_suporte,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )


    async def start_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Primeiro passo: pede o CEP"""
        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id
        if not storage.get_cart_items(user_id):
            await query.edit_message_text("Seu carrinho está vazio!")
            return ConversationHandler.END

        await query.edit_message_text("📍 Para entrega, por favor, digite o seu **CEP**:")
        return CEP

    async def get_cep(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Recebe o CEP e consulta a API"""
        cep_digitado = update.message.text
        endereco_base = buscar_cep(cep_digitado)

        if not endereco_base:
            await update.message.reply_text(
                "❌ Não consegui encontrar esse CEP.\n\n"
                "Por favor, verifique o número ou chame nosso suporte para finalizar manualmente: @Vinicius"
            )
            return CEP 

        context.user_data['temp_addr'] = endereco_base
        await update.message.reply_text(
            f"📍 Localizado: {endereco_base}\n\n"
            "Agora, digite o **número** da residência e complemento (se houver):"
        )
        return NUMERO

    async def get_numero(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Recebe o número e monta o endereço final"""
        complemento = update.message.text
        endereco_completo = f"{context.user_data['temp_addr']}, nº {complemento}"
        context.user_data['endereco'] = endereco_completo

        keyboard = [
            [InlineKeyboardButton("💳 Cartão", callback_data="pay_Cartao"),
            InlineKeyboardButton("💸 PIX", callback_data="pay_PIX")],
            [InlineKeyboardButton("💰 Dinheiro", callback_data="pay_Dinheiro")]
        ]
        
        await update.message.reply_text(
            f"✅ Endereço confirmado: {endereco_completo}\n\n"
            "Como deseja realizar o **Pagamento**?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return PAGAMENTO

    async def finish_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user_id = update.effective_user.id
        metodo_pgto = query.data.replace("pay_", "")
        
        itens = storage.get_cart_items(user_id)
        total = sum(i['preco'] for i in itens)
        
        pedido = {
            "id": len(storage.data.get("orders", [])) + 1,
            "user_id": user_id,
            "cliente": update.effective_user.first_name,
            "itens": [i['nome'] for i in itens],
            "total": total,
            "endereco": context.user_data['endereco'],
            "pagamento": metodo_pgto,
            "status": "Pendente"
        }
        
        storage.save_order(pedido)
        storage.clear_cart(user_id)
        
        await query.edit_message_text(f"✅ Pedido #{pedido['id']} finalizado! Em breve entraremos em contacto para o pagamento via {metodo_pgto}.")
        
        # Notificar Admin
        from src.config import ADMIN_ID
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"📦 **NOVO PEDIDO #{pedido['id']}**\nCliente: {pedido['cliente']}\nTotal: R$ {total:.2f}\nEndereço: {pedido['endereco']}")
        
        return ConversationHandler.END


    checkout_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_checkout, pattern="^checkout$")],
        states={
            CEP: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_cep)],
            NUMERO: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_numero)],
            PAGAMENTO: [CallbackQueryHandler(finish_checkout, pattern="^pay_")]
        },
        fallbacks=[CommandHandler("cancelar", lambda u, c: ConversationHandler.END)],
        per_message=False
    )



    return {
        "start": CommandHandler("start", start),
        "catalogo_cmd": CommandHandler("catalogo", show_categories),
        "main_menu_callback": CallbackQueryHandler(start, pattern="^main_menu$"),
        "open_catalogo": CallbackQueryHandler(show_categories, pattern="^main_catalogo$"),
        "show_products": CallbackQueryHandler(show_products_by_category, pattern="^cat_"),

        "add_to_cart": CallbackQueryHandler(add_cart_callback, pattern="^add_cart_"),
        "ver_carrinho_cmd": CommandHandler("carrinho", view_cart),
        "ver_carrinho_btn": CallbackQueryHandler(view_cart, pattern="^ver_carrinho$"),
        "clear_cart": CallbackQueryHandler(clear_cart_callback, pattern="^clear_cart$"),

        "suporte": CallbackQueryHandler(suporte_callback, pattern="^suporte_config$"),

        "checkout_handler": checkout_conv,
    }


def buscar_cep(cep):
    cep = cep.replace("-", "").replace(".", "").strip()
    url = f"https://viacep.com.br/ws/{cep}/json/"
    try:
        with urllib.request.urlopen(url) as response:
            data = json.loads(response.read().decode())
            if "erro" in data: return None
            return f"{data['logradouro']}, {data['bairro']}, {data['localidade']}-{data['uf']}"
    except:
        return None