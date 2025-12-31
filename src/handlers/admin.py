from telegram import Update, ReplyKeyboardRemove, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters, CallbackQueryHandler

CATEGORIA, IS_NOVIDADE, NOME, DESCRICAO, PRECO, FOTO = range(6)

def setup_admin_handlers(storage):
    """
    Factory que injeta a dependência do storage e retorna o ConversationHandler.
    """

    async def start_add_product(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Inicia o cadastro com botões de categoria"""
        query = update.callback_query
        texto = "📂 Escolha a **Categoria** do produto:"
        
        user_id = update.effective_user.id
        if not storage.is_admin(user_id):
            await update.effective_message.reply_text("⛔ Acesso negado. Você não é um administrador.")
            return

        keyboard = [
            [InlineKeyboardButton("📿 Colar", callback_data="set_cat_Colar"),
            InlineKeyboardButton("💍 Anel", callback_data="set_cat_Anel")],
            [InlineKeyboardButton("✨ Outros", callback_data="set_cat_Outros")]
        ]
        
        if query:
            await query.answer()
            await query.edit_message_text(texto, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
        else:
            await update.message.reply_text(texto, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
            
        return CATEGORIA

    async def get_categoria(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        categoria_principal = query.data.replace("set_cat_", "")
        context.user_data['temp_product'] = {"categorias": [categoria_principal]}
        
        keyboard = [
            [InlineKeyboardButton("✅ Sim", callback_data="novidade_sim"),
            InlineKeyboardButton("❌ Não", callback_data="novidade_nao")]
        ]
        
        await query.edit_message_text(
            f"Categoria '{categoria_principal}' selecionada.\n\n🌟 **Deseja que este item apareça também em Novidades?**",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        return IS_NOVIDADE
        
    async def get_is_novidade(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        if query.data == "novidade_sim":
            if "Novidades" not in context.user_data['temp_product']['categorias']:
                context.user_data['temp_product']['categorias'].append("Novidades")
        
        await query.edit_message_text("Ótimo! Agora, qual é o **Nome** do produto?")
        return NOME

    async def get_nome(update: Update, context: ContextTypes.DEFAULT_TYPE):
        context.user_data['temp_product']['novo_prod_nome'] = update.message.text
        await update.message.reply_text("Escreva a **descrição**:")
        return DESCRICAO

    async def get_descricao(update: Update, context: ContextTypes.DEFAULT_TYPE):
        context.user_data['temp_product']['novo_prod_desc'] = update.message.text
        await update.message.reply_text("Qual o **preço**? (Ex: 49.90)")
        return PRECO

    async def get_preco(update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            texto = update.message.text.replace(',', '.')
            context.user_data['temp_product']['novo_prod_preco'] = float(texto)
            await update.message.reply_text("Agora, envie a **foto**:")
            return FOTO
        except ValueError:
            await update.message.reply_text("Valor inválido. Use números (ex: 45.00):")
            return PRECO

    async def get_foto(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Último passo: recebe a foto e salva no JSON"""
        foto_id = update.message.photo[-1].file_id
        
        dados = context.user_data.get('temp_product', {})
        
        novo_produto = {
            "id": len(storage.get_all_products()) + 1,
            "categoria": dados.get('categorias', []),
            "nome": dados.get('novo_prod_nome', 'Sem nome'),
            "descricao": dados.get('novo_prod_desc', 'Sem descrição'),
            "preco": dados.get('novo_prod_preco', 0.0),
            "imagem_id": foto_id
        }
        
        storage.add_product(novo_produto)
        
        context.user_data.pop('temp_product', None)
    
        await update.message.reply_text("✅ Produto cadastrado com sucesso no catálogo!")
        return ConversationHandler.END

    async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("Cancelado.", reply_markup=ReplyKeyboardRemove())
        return ConversationHandler.END

    async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Exibe as opções de gestão para o ADM"""
        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id
        if not storage.is_admin(user_id):
            await update.effective_message.reply_text("⛔ Acesso negado. Você não é um administrador.")
            return

        keyboard = [
            [InlineKeyboardButton("📦 Ver Pedidos", callback_data="admin_list_orders")],
            [InlineKeyboardButton("➕ Adicionar Produto", callback_data="admin_add_prod")],
            [InlineKeyboardButton("🗑️ Remover Produto", callback_data="admin_select_cat_del")], # Novo
            [InlineKeyboardButton("⬅️ Voltar ao Menu", callback_data="main_menu")]
        ]
        
        await query.edit_message_text(
            "🛠 **Painel de Controle Administrativo**\nEscolha uma opção:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )


    async def list_to_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Lista os produtos para o ADM escolher qual deletar"""
        query = update.callback_query
        await query.answer()
        
        produtos = storage.get_all_products()
        if not produtos:
            await query.edit_message_text("Não há produtos no catálogo.", 
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Voltar", callback_data="admin_painel")]]))
            return

        texto = "🗑️ **Selecione o produto para REMOVER:**\n\n"
        keyboard = []
        
        for p in produtos:
            # Cria um botão para cada produto
            keyboard.append([InlineKeyboardButton(f"❌ {p['nome']} (R$ {p['preco']})", callback_data=f"del_prod_{p['id']}")])
        
        keyboard.append([InlineKeyboardButton("⬅️ Voltar", callback_data="admin_painel")])
        
        await query.edit_message_text(texto, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    async def confirm_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Executa a exclusão após o clique"""
        query = update.callback_query
        product_id = int(query.data.replace("del_prod_", ""))
        
        if storage.delete_product(product_id):
            await query.answer("✅ Produto removido com sucesso!", show_alert=True)
        else:
            await query.answer("❌ Erro ao remover produto.", show_alert=True)
        
        # Atualiza a lista para mostrar que o item sumiu
        await list_to_delete(update, context)

    async def list_orders_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Lista os pedidos salvos no JSON para o ADM"""
        query = update.callback_query
        await query.answer()
        
        # Acessamos os dados através do storage injetado
        pedidos = storage.data.get("orders", [])
        
        if not pedidos:
            await query.edit_message_text(
                "Nenhum pedido encontrado no sistema.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Voltar", callback_data="admin_painel")]])
            )
            return

        texto = "📋 **Últimos Pedidos:**\n\n"
        for p in pedidos:
                texto += (
                    f"🔹 **Pedido #{p.get('id', 'N/A')}**\n"
                    f"👤 Cliente: {p.get('cliente', 'Desconhecido')}\n"
                    f"💰 Total: R$ {p.get('total', 0.0):.2f}\n"
                    f"📍 Endereço: {p.get('endereco', 'Não informado')}\n" # <-- Solução aqui
                    f"💳 Pgto: {p.get('pagamento', 'N/A')}\n"
                    f"--------------------------\n"
                )
        
        keyboard = [[InlineKeyboardButton("⬅️ Voltar ao Painel", callback_data="admin_painel")]]
        await query.edit_message_text(texto, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")


    # Maquina de Estados
    admin_conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("add", start_add_product),
            CallbackQueryHandler(start_add_product, pattern="^admin_add_prod$")
        ],
        states={
            CATEGORIA: [CallbackQueryHandler(get_categoria, pattern="^set_cat_")],
            IS_NOVIDADE: [CallbackQueryHandler(get_is_novidade, pattern="^novidade_")],
            NOME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_nome)],
            DESCRICAO: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_descricao)],
            PRECO: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_preco)],
            FOTO: [MessageHandler(filters.PHOTO, get_foto)],
        },
        fallbacks=[CommandHandler("cancelar", cancel)],
        per_message=False
    )

    return {
        "conv": admin_conv_handler,
        "panel": CallbackQueryHandler(admin_panel, pattern="^admin_painel$"),

        "select_del": CallbackQueryHandler(list_to_delete, pattern="^admin_select_cat_del$"),
        "exec_del": CallbackQueryHandler(confirm_delete, pattern="^del_prod_"),
        "list": CallbackQueryHandler(list_orders_callback, pattern="^admin_list_orders$"),
    }
