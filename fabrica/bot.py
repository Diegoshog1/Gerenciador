"""
Bot do Telegram da fábrica — as aprovações chegam no seu celular.

Use um bot SEPARADO do bot da Maya (crie outro no @BotFather), porque dois
programas não podem ler o mesmo bot ao mesmo tempo.

Comandos:
  /pauta [tema]     — 5 ideias para o canal em inglês
  /pautabr [tema]   — 5 ideias EXCLUSIVAS para o canal brasileiro (ligadas ao Brasil)
  /status           — produções e em que etapa está cada idioma
  /pacote <id> [en|pt] — reenvia um pacote aprovado

Depois de aprovar um roteiro em inglês, aparece o botão
"🇧🇷 Gerar versão em português", que adapta o mesmo episódio para o canal brasileiro.

Variáveis de ambiente:
  FABRICA_BOT_TOKEN   — token do bot da fábrica
  TELEGRAM_OWNER_ID   — seu ID (só você pode usar o bot)
  ANTHROPIC_API_KEY   — chave da API Anthropic
"""

import asyncio
import os

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ContextTypes, MessageHandler, filters)

from . import pipeline

DONO = int(os.environ.get("TELEGRAM_OWNER_ID", "0") or 0)
BANDEIRA = {"en": "🇺🇸", "pt": "🇧🇷"}


def _e_dono(update: Update) -> bool:
    return update.effective_user is not None and update.effective_user.id == DONO


def _avisador(context: ContextTypes.DEFAULT_TYPE, chat_id: int):
    """Permite que a fábrica (rodando em outra thread) mande avisos de progresso."""
    loop = asyncio.get_running_loop()

    def avisar(texto: str) -> None:
        asyncio.run_coroutine_threadsafe(context.bot.send_message(chat_id, texto), loop)
    return avisar


async def _enviar_roteiro(chat, estado: dict, idioma: str) -> None:
    versao = estado["versoes"][idioma]
    chk = versao["checagem"]
    graves = sum(1 for p in chk["problemas"] if p["gravidade"] == "grave")
    texto = (
        f"{BANDEIRA[idioma]} *Roteiro pronto*: {versao['roteiro']['titulo_provisorio']}\n\n"
        f"{'✅' if chk['aprovado'] else '⚠️'} Checagem: {chk['resumo']}\n"
        f"Problemas graves restantes: {graves}\n"
        f"Anti-junk: {'✅ limpo' if not versao.get('antijunk') else '⚠️ ' + str(len(versao['antijunk'])) + ' alerta(s) — veja no arquivo'}\n\n"
        "Leia o arquivo e escolha:"
    )
    botoes = InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Aprovar", callback_data=f"apr:{idioma}:{estado['id']}"),
        InlineKeyboardButton("✏️ Pedir mudanças", callback_data=f"ref:{idioma}:{estado['id']}"),
    ]])
    with pipeline.caminho_roteiro(estado["id"], idioma).open("rb") as f:
        await chat.send_document(f, filename=f"roteiro_{idioma}.md")
    await chat.send_message(texto, parse_mode="Markdown", reply_markup=botoes)


async def _falha(chat, erro: Exception) -> None:
    await chat.send_message(f"❌ Algo deu errado: {erro}")


# ─── Comandos ────────────────────────────────────────────────────────────────

async def _pauta(update: Update, context: ContextTypes.DEFAULT_TYPE, idioma: str) -> None:
    if not _e_dono(update):
        return
    tema = " ".join(context.args)
    chat = update.effective_chat
    await chat.send_message(f"💡 Gerando ideias para o canal {BANDEIRA[idioma]}...")
    try:
        ideias = await asyncio.to_thread(pipeline.nova_pauta, tema, 5, idioma)
    except Exception as e:
        return await _falha(chat, e)

    for n, ideia in enumerate(ideias):
        texto = (
            f"{BANDEIRA[idioma]} *{n + 1}. {ideia.titulo_provisorio}*\n"
            f"_{ideia.serie}_\n\n"
            f"🎣 {ideia.gancho}\n\n"
            f"💬 {ideia.por_que_funciona}\n"
            f"🖼️ {', '.join(ideia.obras_principais)}"
        )
        botao = InlineKeyboardMarkup([[InlineKeyboardButton("🎬 Produzir", callback_data=f"prod:{idioma}:{n}")]])
        await chat.send_message(texto, parse_mode="Markdown", reply_markup=botao)


async def cmd_pauta(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _pauta(update, context, "en")


async def cmd_pautabr(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _pauta(update, context, "pt")


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _e_dono(update):
        return
    producoes = pipeline.listar()
    if not producoes:
        await update.effective_chat.send_message("Nenhuma produção ainda. Use /pauta ou /pautabr.")
        return
    linhas = [f"• `{e['id']}` — {pipeline.resumo_status(e)}" for e in producoes[-15:]]
    await update.effective_chat.send_message("\n".join(linhas), parse_mode="Markdown")


async def cmd_pacote(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _e_dono(update) or not context.args:
        return
    vid = context.args[0]
    idioma = context.args[1] if len(context.args) > 1 and context.args[1] in pipeline.IDIOMAS else "en"
    caminho = pipeline.caminho_pacote(vid, idioma)
    if not caminho.exists():
        await update.effective_chat.send_message("Pacote não encontrado.")
        return
    with caminho.open("rb") as f:
        await update.effective_chat.send_document(f, filename=caminho.name)


# ─── Botões ──────────────────────────────────────────────────────────────────

async def on_botao(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _e_dono(update):
        return
    q = update.callback_query
    await q.answer()
    acao, idioma, valor = q.data.split(":", 2)
    chat = update.effective_chat
    avisar = _avisador(context, chat.id)

    try:
        if acao == "prod":
            ideia = pipeline.pauta_atual(idioma)[int(valor)]
            await q.edit_message_reply_markup(None)
            await chat.send_message(f"🎬 Produzindo {BANDEIRA[idioma]}: {ideia.titulo_provisorio}\nIsso leva alguns minutos.")
            estado = await asyncio.to_thread(pipeline.produzir_roteiro, ideia, avisar, idioma)
            await _enviar_roteiro(chat, estado, idioma)

        elif acao == "ref":
            context.user_data["refazer"] = (valor, idioma)
            await chat.send_message("✏️ Escreva o que mudar (pode ser em português):")

        elif acao == "apr":
            await q.edit_message_reply_markup(None)
            caminho = await asyncio.to_thread(pipeline.aprovar, valor, avisar, idioma)
            with caminho.open("rb") as f:
                await chat.send_document(f, filename=caminho.name)

            estado = pipeline.carregar(valor)
            passos = (
                "📦 Pacote pronto! Próximos passos:\n"
                "1. Grave a narração (ou cole no ElevenLabs)\n"
                "2. Baixe as imagens da lista\n"
                "3. Grave suas mãos desenhando e o flash final\n"
                "4. Monte no CapCut/DaVinci"
            )
            if idioma == "en" and "pt" not in estado["versoes"]:
                botao = InlineKeyboardMarkup([[
                    InlineKeyboardButton("🇧🇷 Gerar versão em português", callback_data=f"br:pt:{valor}"),
                ]])
                await chat.send_message(passos, reply_markup=botao)
            else:
                await chat.send_message(passos)

        elif acao == "br":
            await q.edit_message_reply_markup(None)
            estado = await asyncio.to_thread(pipeline.adaptar_para_pt, valor, avisar)
            await _enviar_roteiro(chat, estado, "pt")

    except Exception as e:
        await _falha(chat, e)


async def on_texto(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _e_dono(update):
        return
    pendente = context.user_data.pop("refazer", None)
    if not pendente:
        await update.effective_chat.send_message("Use /pauta, /pautabr ou /status.")
        return
    vid, idioma = pendente
    chat = update.effective_chat
    try:
        estado = await asyncio.to_thread(pipeline.refazer_roteiro, vid, update.message.text,
                                         _avisador(context, chat.id), idioma)
        await _enviar_roteiro(chat, estado, idioma)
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
    app.add_handler(CommandHandler("pautabr", cmd_pautabr))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("pacote", cmd_pacote))
    app.add_handler(CallbackQueryHandler(on_botao))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_texto))
    print("🏭 Fábrica rodando no Telegram... Ctrl+C para parar.")
    app.run_polling()
