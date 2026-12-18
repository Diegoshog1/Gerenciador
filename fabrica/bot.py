"""
Bot do Telegram da fábrica — as aprovações chegam no seu celular.

Use um bot SEPARADO do bot da Maya (crie outro no @BotFather), porque dois
programas não podem ler o mesmo bot ao mesmo tempo.

Comandos:
  /pauta [tema]   — sugere 5 ideias; toque em "Produzir" na que quiser
  /status         — mostra as produções e em que etapa estão
  /pacote <id>    — reenvia o pacote de um vídeo aprovado

Variáveis de ambiente:
  FABRICA_BOT_TOKEN   — token do bot da fábrica
  TELEGRAM_OWNER_ID   — seu ID (só você pode usar o bot)
  ANTHROPIC_API_KEY   — chave da API Anthropic
"""

import asyncio
import os
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ContextTypes, MessageHandler, filters)

from . import pipeline

DONO = int(os.environ.get("TELEGRAM_OWNER_ID", "0") or 0)


def _e_dono(update: Update) -> bool:
    return update.effective_user is not None and update.effective_user.id == DONO


def _avisador(context: ContextTypes.DEFAULT_TYPE, chat_id: int):
    """Permite que a fábrica (rodando em outra thread) mande avisos de progresso."""
    loop = asyncio.get_running_loop()

    def avisar(texto: str) -> None:
        asyncio.run_coroutine_threadsafe(context.bot.send_message(chat_id, texto), loop)
    return avisar


async def _enviar_roteiro(update_chat, estado: dict) -> None:
    caminho = pipeline.PASTA / estado["id"] / "roteiro.md"
    chk = estado["checagem"]
    graves = sum(1 for p in chk["problemas"] if p["gravidade"] == "grave")
    texto = (
        f"📝 *Roteiro pronto*: {estado['roteiro']['titulo_provisorio']}\n\n"
        f"{'✅' if chk['aprovado'] else '⚠️'} Checagem: {chk['resumo']}\n"
        f"Problemas graves restantes: {graves}\n\n"
        "Leia o arquivo e escolha:"
    )
    botoes = InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Aprovar", callback_data=f"apr:{estado['id']}"),
        InlineKeyboardButton("✏️ Pedir mudanças", callback_data=f"ref:{estado['id']}"),
    ]])
    with caminho.open("rb") as f:
        await update_chat.send_document(f, filename="roteiro.md")
    await update_chat.send_message(texto, parse_mode="Markdown", reply_markup=botoes)


async def _falha(chat, erro: Exception) -> None:
    await chat.send_message(f"❌ Algo deu errado: {erro}")


# ─── Comandos ────────────────────────────────────────────────────────────────

async def cmd_pauta(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _e_dono(update):
        return
    tema = " ".join(context.args)
    chat = update.effective_chat
    await chat.send_message("💡 Gerando ideias...")
    try:
        ideias = await asyncio.to_thread(pipeline.nova_pauta, tema)
    except Exception as e:
        return await _falha(chat, e)

    for n, ideia in enumerate(ideias):
        texto = (
            f"*{n + 1}. {ideia.titulo_provisorio}*\n"
            f"_{ideia.serie}_\n\n"
            f"🎣 {ideia.gancho}\n\n"
            f"💬 {ideia.por_que_funciona}\n"
            f"🖼️ {', '.join(ideia.obras_principais)}"
        )
        botao = InlineKeyboardMarkup([[InlineKeyboardButton("🎬 Produzir", callback_data=f"prod:{n}")]])
        await chat.send_message(texto, parse_mode="Markdown", reply_markup=botao)


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _e_dono(update):
        return
    producoes = pipeline.listar()
    if not producoes:
        await update.effective_chat.send_message("Nenhuma produção ainda. Use /pauta.")
        return
    linhas = [f"• `{e['id']}` — {e['status']}" for e in producoes[-15:]]
    await update.effective_chat.send_message("\n".join(linhas), parse_mode="Markdown")


async def cmd_pacote(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _e_dono(update) or not context.args:
        return
    caminho = pipeline.PASTA / context.args[0] / "pacote.md"
    if not caminho.exists():
        await update.effective_chat.send_message("Pacote não encontrado.")
        return
    with caminho.open("rb") as f:
        await update.effective_chat.send_document(f, filename="pacote.md")


# ─── Botões ──────────────────────────────────────────────────────────────────

async def on_botao(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _e_dono(update):
        return
    q = update.callback_query
    await q.answer()
    acao, valor = q.data.split(":", 1)
    chat = update.effective_chat
    avisar = _avisador(context, chat.id)

    try:
        if acao == "prod":
            ideias = pipeline.pauta_atual()
            ideia = ideias[int(valor)]
            await q.edit_message_reply_markup(None)
            await chat.send_message(f"🎬 Produzindo: {ideia.titulo_provisorio}\nIsso leva alguns minutos.")
            estado = await asyncio.to_thread(pipeline.produzir_roteiro, ideia, avisar)
            await _enviar_roteiro(chat, estado)

        elif acao == "ref":
            context.user_data["refazer"] = valor
            await chat.send_message("✏️ Escreva o que mudar (pode ser em português):")

        elif acao == "apr":
            await q.edit_message_reply_markup(None)
            caminho: Path = await asyncio.to_thread(pipeline.aprovar, valor, avisar)
            with caminho.open("rb") as f:
                await chat.send_document(f, filename="pacote.md")
            await chat.send_message(
                "📦 Pacote pronto! Próximos passos:\n"
                "1. Cole a narração no ElevenLabs\n"
                "2. Baixe as imagens da lista\n"
                "3. Grave suas mãos desenhando e o flash final\n"
                "4. Monte no CapCut/DaVinci e me mande o link para revisar"
            )
    except Exception as e:
        await _falha(chat, e)


async def on_texto(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _e_dono(update):
        return
    vid = context.user_data.pop("refazer", None)
    if not vid:
        await update.effective_chat.send_message("Use /pauta para começar ou /status para ver as produções.")
        return
    chat = update.effective_chat
    try:
        estado = await asyncio.to_thread(pipeline.refazer_roteiro, vid, update.message.text,
                                         _avisador(context, chat.id))
        await _enviar_roteiro(chat, estado)
    except Exception as e:
        await _falha(chat, e)


def main() -> None:
    token = os.environ.get("FABRICA_BOT_TOKEN")
    if not token:
        print("❌ FABRICA_BOT_TOKEN não definido. Crie um bot novo no @BotFather e coloque no .env.")
        return
    if not DONO:
        print("❌ TELEGRAM_OWNER_ID não definido — sem ele ninguém consegue usar o bot.")
        return
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY não definido.")
        return

    app = Application.builder().token(token).concurrent_updates(True).build()
    app.add_handler(CommandHandler("pauta", cmd_pauta))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("pacote", cmd_pacote))
    app.add_handler(CallbackQueryHandler(on_botao))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_texto))
    print("🏭 Fábrica rodando no Telegram... Ctrl+C para parar.")
    app.run_polling()
