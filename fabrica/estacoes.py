"""
As estações da fábrica. Cada função é um agente com uma única tarefa.

  1. gerar_pauta      — sugere ideias de vídeo
  2. pesquisar        — monta um dossiê com fontes (busca na web)
  3. escrever_roteiro — escreve o roteiro no formato do canal
  4. checar_roteiro   — confere fatos e frases genéricas
     revisar_roteiro  — corrige o roteiro (com a checagem e/ou o seu feedback)
  8. embalar          — títulos, thumbnails, descrição, tags
"""

import json

import anthropic

from .estilo import GUIA_DO_CANAL
from .modelos import Checagem, Embalagem, Ideia, ListaIdeias, Roteiro

client = anthropic.Anthropic()

MODELO = "claude-opus-5-5"
# Se o modelo recusar um pedido (filtro de segurança), a API tenta de novo
# automaticamente em outro modelo, na mesma chamada.
BETAS = ["server-side-fallback-2026-07-01"]


class RecusaDoModelo(RuntimeError):
    pass


def _system(papel: str) -> list:
    """Guia do canal (em cache) + papel do agente."""
    return [
        {"type": "text", "text": GUIA_DO_CANAL, "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": papel},
    ]


def _estruturado(formato, papel: str, pedido: str, esforco: str = "high"):
    """Chama o Claude e devolve a resposta já validada no formato pedido."""
    # Streaming: roteiros longos passariam do limite de tempo de uma chamada comum.
    with client.beta.messages.stream(
        model=MODELO,
        max_tokens=32000,
        betas=BETAS,
        fallbacks="default",
        system=_system(papel),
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

def gerar_pauta(ja_feitos: list[str], tema: str = "", quantidade: int = 5) -> list[Ideia]:
    papel = """You are the channel's editorial planner.
Suggest video ideas that fit the style guide. Prefer stories with strong documented
facts, a human drama, and artworks with public-domain images available.
Mix series. Avoid ideas too close to videos already made."""

    feitos = "\n".join(f"- {t}" for t in ja_feitos) or "(none yet)"
    pedido = f"""Suggest {quantidade} video ideas.
Theme or direction from the creator (optional): {tema or "free choice"}

Videos already made or in production (do not repeat or overlap):
{feitos}"""
    return _estruturado(ListaIdeias, papel, pedido, esforco="medium").ideias


# ─── 2. Pesquisa (com busca na web) ──────────────────────────────────────────

def pesquisar(ideia: Ideia) -> str:
    """Devolve um dossiê em texto, com fontes, para o roteirista."""
    papel = """You are the channel's researcher.
Search the web and build a fact dossier for the scriptwriter. For every fact give the
source URL. Clearly separate documented facts, disputed claims and legends.
Prefer museum sites, court/police records, academic sources and major newspapers.
Include: timeline, key people, exact quotes (with source), numbers, visual details of
the artworks, and 3–5 little-known details that would surprise viewers.
Write the dossier in English, in plain structured notes."""

    pedido = f"""Research this video:

Title: {ideia.titulo_provisorio}
Series: {ideia.serie}
Hook: {ideia.gancho}
Artworks: {", ".join(ideia.obras_principais)}"""

    ferramentas = [{"type": "web_search_20260318", "name": "web_search", "max_uses": 12}]
    mensagens = [{"role": "user", "content": pedido}]

    with client.beta.messages.stream(
        model=MODELO,
        max_tokens=32000,
        betas=BETAS,
        fallbacks="default",
        system=_system(papel),
        tools=ferramentas,
        output_config={"effort": "high"},
        messages=mensagens,
    ) as stream:
        resposta = stream.get_final_message()

    # Buscas longas podem pausar; a API continua de onde parou.
    for _ in range(5):
        if resposta.stop_reason != "pause_turn":
            break
        mensagens.append({"role": "assistant", "content": resposta.content})
        with client.beta.messages.stream(
            model=MODELO,
            max_tokens=32000,
            betas=BETAS,
            fallbacks="default",
            system=_system(papel),
            tools=ferramentas,
            output_config={"effort": "high"},
            messages=mensagens,
        ) as stream:
            resposta = stream.get_final_message()

    if resposta.stop_reason == "refusal":
        raise RecusaDoModelo("O modelo recusou a pesquisa.")

    return "\n".join(b.text for b in resposta.content if b.type == "text").strip()


# ─── 3. Roteiro ──────────────────────────────────────────────────────────────

PAPEL_ROTEIRISTA = """You are the channel's scriptwriter.
Write a complete 15–25 minute narration script (about 2,300–3,500 words of narration)
following the fixed structure and writing rules of the style guide.
Use ONLY facts from the research dossier; if a fact is not in the dossier, leave it out.
Narration must be ready to paste into a text-to-speech tool: no headings, no stage
directions inside the narration except "[pause]"."""


def escrever_roteiro(ideia: Ideia, dossie: str) -> Roteiro:
    pedido = f"""Write the script for:

Title: {ideia.titulo_provisorio}
Series: {ideia.serie}
Hook idea: {ideia.gancho}

RESEARCH DOSSIER:
{dossie}"""
    return _estruturado(Roteiro, PAPEL_ROTEIRISTA, pedido, esforco="high")


# ─── 4. Checagem e revisão ───────────────────────────────────────────────────

def checar_roteiro(roteiro: Roteiro, dossie: str) -> Checagem:
    papel = """You are the channel's fact-checker and style editor. Be strict.
1. Check every factual claim in the narration against the research dossier.
   Any claim not supported by the dossier, any invented quote or number = 'grave'.
2. Flag legend presented as fact = 'grave'.
3. Flag every banned phrase or generic-AI wording = 'media'.
4. Flag weak hooks, missing structure parts (detail, hands segment, verdict, flash) = 'media'.
5. Minor rhythm or clarity issues = 'leve'."""

    pedido = f"""SCRIPT (JSON):
{roteiro.model_dump_json(indent=1)}

RESEARCH DOSSIER:
{dossie}"""
    return _estruturado(Checagem, papel, pedido, esforco="high")


def revisar_roteiro(roteiro: Roteiro, dossie: str, checagem: Checagem | None = None,
                    feedback: str = "") -> Roteiro:
    pedido = f"""Revise this script. Keep what works; fix what is listed.

CURRENT SCRIPT (JSON):
{roteiro.model_dump_json(indent=1)}
"""
    if checagem:
        pedido += f"\nFACT-CHECK REPORT (fix every 'grave' and 'media' item):\n{checagem.model_dump_json(indent=1)}\n"
    if feedback:
        pedido += f"\nCREATOR'S FEEDBACK (highest priority; it may be in Portuguese):\n{feedback}\n"
    pedido += f"\nRESEARCH DOSSIER:\n{dossie}"
    return _estruturado(Roteiro, PAPEL_ROTEIRISTA, pedido, esforco="high")


# ─── 8. Embalagem ────────────────────────────────────────────────────────────

def embalar(roteiro: Roteiro) -> Embalagem:
    papel = """You are the channel's packaging specialist (titles, thumbnails, metadata).
Titles: curiosity without lying; the video must deliver what the title promises.
Give exactly 3 titles and 3 thumbnail concepts in the channel's two-ink tattoo-flash style.
Description: 2 short hook paragraphs, a 'Sources' list taken from the script's sources,
and a line 'Chapters: (fill in after editing)'."""

    pedido = f"SCRIPT (JSON):\n{roteiro.model_dump_json(indent=1)}"
    return _estruturado(Embalagem, papel, pedido, esforco="medium")


def para_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)
