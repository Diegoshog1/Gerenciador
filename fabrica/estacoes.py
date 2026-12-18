"""
As estações da fábrica. Cada função é um agente com uma única tarefa.

  1. gerar_pauta      — sugere ideias de vídeo (en ou pt)
  2. pesquisar        — monta um dossiê com fontes (busca na web)
  3. escrever_roteiro — escreve o roteiro no formato do canal (en ou pt)
     adaptar_para_pt  — reescreve um roteiro aprovado em inglês para o canal brasileiro
  4. checar_roteiro   — confere fatos e frases genéricas
     revisar_roteiro  — corrige o roteiro (com a checagem e/ou o seu feedback)
  8. embalar          — títulos, thumbnails, descrição, tags

Todas recebem `idioma` ("en" ou "pt"), que escolhe o guia de estilo do canal certo.
"""

import anthropic

from .antijunk import CHECKLIST_JULGAMENTO
from .estilo import GUIAS
from .modelos import Checagem, Embalagem, Ideia, ListaIdeias, Roteiro

client = anthropic.Anthropic()

MODELO = "claude-opus-5-5"
# Se o modelo recusar um pedido (filtro de segurança), a API tenta de novo
# automaticamente em outro modelo, na mesma chamada.
BETAS = ["server-side-fallback-2026-07-01"]

NOME_IDIOMA = {"en": "English", "pt": "Brazilian Portuguese"}


class RecusaDoModelo(RuntimeError):
    pass


def _system(papel: str, idioma: str) -> list:
    """Guia do canal do idioma (em cache) + papel do agente."""
    return [
        {"type": "text", "text": GUIAS[idioma], "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": papel + f"\n\nThe channel's language is {NOME_IDIOMA[idioma]}."},
    ]


def _estruturado(formato, papel: str, pedido: str, idioma: str, esforco: str = "high"):
    """Chama o Claude e devolve a resposta já validada no formato pedido."""
    # Streaming: roteiros longos passariam do limite de tempo de uma chamada comum.
    with client.beta.messages.stream(
        model=MODELO,
        max_tokens=32000,
        betas=BETAS,
        fallbacks="default",
        system=_system(papel, idioma),
        output_format=formato,
        output_config={"effort": esforco},
        messages=[{"role": "user", "content": pedido}],
    ) as stream:
        resposta = stream.get_final_message()
    if resposta.stop_reason == "refusal":
        raise RecusaDoModelo("O modelo recusou o pedido.")
    if resposta.stop_reason == "max_tokens":
        raise RuntimeError("A resposta foi cortada (max_tokens). Tente de novo.")
    return resposta.parsed_output


# ─── 1. Pauta ────────────────────────────────────────────────────────────────

def gerar_pauta(ja_feitos: list[str], tema: str = "", quantidade: int = 5,
                idioma: str = "en") -> list[Ideia]:
    papel = """You are the channel's editorial planner.
Suggest video ideas that fit the style guide. Prefer stories with strong documented
facts, a human drama, and artworks with public-domain images available.
Mix series. Avoid ideas too close to videos already made."""
    if idioma == "pt":
        papel += """
These are EXCLUSIVE episodes for the Brazilian channel: every idea must have a strong link
to Brazil or the Portuguese-speaking world (Brazilian artists, museums, crimes, tattoo
history in Brazil, Portugal, Lusophone Africa). Ideas that work just as well in English
belong to the English channel, not here."""

    feitos = "\n".join(f"- {t}" for t in ja_feitos) or "(none yet)"
    pedido = f"""Suggest {quantidade} video ideas.
Theme or direction from the creator (optional): {tema or "free choice"}

Videos already made or in production (do not repeat or overlap):
{feitos}"""
    return _estruturado(ListaIdeias, papel, pedido, idioma, esforco="medium").ideias


# ─── 2. Pesquisa (com busca na web) ──────────────────────────────────────────

def pesquisar(ideia: Ideia, idioma: str = "en") -> str:
    """Devolve um dossiê em texto, com fontes, para o roteirista."""
    papel = """You are the channel's researcher.
Search the web and build a fact dossier for the scriptwriter. For every fact give the
source URL. Clearly separate documented facts, disputed claims and legends.
Prefer museum sites, court/police records, academic sources and major newspapers.
Include: timeline, key people, exact quotes (with source), numbers, visual details of
the artworks, and 3–5 little-known details that would surprise viewers.
Write the dossier in English, in plain structured notes."""
    if idioma == "pt":
        papel += "\nAlso search Portuguese-language sources (Brazilian archives, newspapers, museums)."

    pedido = f"""Research this video:

Title: {ideia.titulo_provisorio}
Series: {ideia.serie}
Hook: {ideia.gancho}
Artworks: {", ".join(ideia.obras_principais)}"""

    ferramentas = [{"type": "web_search_20260318", "name": "web_search", "max_uses": 12}]
    mensagens = [{"role": "user", "content": pedido}]

    def chamar():
        with client.beta.messages.stream(
            model=MODELO,
            max_tokens=32000,
            betas=BETAS,
            fallbacks="default",
            system=_system(papel, idioma),
            tools=ferramentas,
            output_config={"effort": "high"},
            messages=mensagens,
        ) as stream:
            return stream.get_final_message()

    resposta = chamar()
    # Buscas longas podem pausar; a API continua de onde parou.
    for _ in range(5):
        if resposta.stop_reason != "pause_turn":
            break
        mensagens.append({"role": "assistant", "content": resposta.content})
        resposta = chamar()

    if resposta.stop_reason == "refusal":
        raise RecusaDoModelo("O modelo recusou a pesquisa.")

    return "\n".join(b.text for b in resposta.content if b.type == "text").strip()


# ─── 3. Roteiro ──────────────────────────────────────────────────────────────

PAPEL_ROTEIRISTA = """You are the channel's scriptwriter.
Write a complete 15–25 minute narration script (about 2,300–3,500 words of narration)
following the fixed structure and writing rules of the style guide.
Use ONLY facts from the research dossier; if a fact is not in the dossier, leave it out.
Narration must be ready to read aloud or paste into a text-to-speech tool: no headings,
no stage directions inside the narration except the pause marker from the style guide.
Write every text field of the script in the channel's language."""


def escrever_roteiro(ideia: Ideia, dossie: str, idioma: str = "en") -> Roteiro:
    pedido = f"""Write the script for:

Title: {ideia.titulo_provisorio}
Series: {ideia.serie}
Hook idea: {ideia.gancho}

RESEARCH DOSSIER:
{dossie}"""
    return _estruturado(Roteiro, PAPEL_ROTEIRISTA, pedido, idioma, esforco="high")


def adaptar_para_pt(roteiro_en: Roteiro, dossie: str) -> Roteiro:
    """Reescreve o roteiro aprovado em inglês para o canal brasileiro (não é tradução literal)."""
    papel = PAPEL_ROTEIRISTA + """

You are adapting an APPROVED English script for the Brazilian sister channel.
Keep the story, the facts, the structure, the verdict and the visual plan.
Rewrite the narration so it sounds as if it had been written in Portuguese from the start,
following the adaptation rules of the style guide. Do not add facts that are not in the dossier."""
    pedido = f"""APPROVED ENGLISH SCRIPT (JSON):
{roteiro_en.model_dump_json(indent=1)}

RESEARCH DOSSIER:
{dossie}"""
    return _estruturado(Roteiro, papel, pedido, "pt", esforco="high")


# ─── 4. Checagem e revisão ───────────────────────────────────────────────────

def checar_roteiro(roteiro: Roteiro, dossie: str, idioma: str = "en") -> Checagem:
    papel = """You are the channel's fact-checker and style editor. Be strict.
1. Check every factual claim in the narration against the research dossier.
   Any claim not supported by the dossier, any invented quote or number = 'grave'.
2. Flag legend presented as fact = 'grave'.
3. Flag every banned phrase or generic-AI wording = 'media'.
4. Flag weak hooks, missing structure parts (detail, hands segment, verdict, flash) = 'media'.
5. Minor rhythm or clarity issues = 'leve'.

""" + CHECKLIST_JULGAMENTO + """
Classify these as 'media' unless marked 'grave' above."""
    if idioma == "pt":
        papel += "\n6. Flag anything that sounds translated or unnatural in Brazilian Portuguese = 'media'."

    pedido = f"""SCRIPT (JSON):
{roteiro.model_dump_json(indent=1)}

RESEARCH DOSSIER:
{dossie}"""
    return _estruturado(Checagem, papel, pedido, idioma, esforco="high")


def revisar_roteiro(roteiro: Roteiro, dossie: str, checagem: Checagem | None = None,
                    feedback: str = "", idioma: str = "en", alertas: list[str] | None = None) -> Roteiro:
    pedido = f"""Revise this script. Keep what works; fix what is listed.

CURRENT SCRIPT (JSON):
{roteiro.model_dump_json(indent=1)}
"""
    if checagem:
        pedido += f"\nFACT-CHECK REPORT (fix every 'grave' and 'media' item):\n{checagem.model_dump_json(indent=1)}\n"
    if alertas:
        pedido += ("\nAUTOMATIC ANTI-JUNK CHECK (counted by code; fix every item: rewrite the flagged "
                   "constructions, cut the banned phrases, replace mood adjectives with concrete facts, "
                   "and rewrite any passage repeated from earlier videos):\n"
                   + "\n".join(f"- {a}" for a in alertas) + "\n")
    if feedback:
        pedido += f"\nCREATOR'S FEEDBACK (highest priority; it may be in Portuguese):\n{feedback}\n"
    pedido += f"\nRESEARCH DOSSIER:\n{dossie}"
    return _estruturado(Roteiro, PAPEL_ROTEIRISTA, pedido, idioma, esforco="high")


# ─── 8. Embalagem ────────────────────────────────────────────────────────────

def embalar(roteiro: Roteiro, idioma: str = "en") -> Embalagem:
    papel = """You are the channel's packaging specialist (titles, thumbnails, metadata).
Titles: curiosity without lying; the video must deliver what the title promises.
Give exactly 3 titles and 3 thumbnail concepts in the channel's two-ink tattoo-flash style.
Description: 2 short hook paragraphs, a sources list taken from the script's sources,
and a line saying chapters will be filled in after editing.
Write titles, thumbnail text, description, tags and pinned comment in the channel's language."""

    pedido = f"SCRIPT (JSON):\n{roteiro.model_dump_json(indent=1)}"
    return _estruturado(Embalagem, papel, pedido, idioma, esforco="medium")
