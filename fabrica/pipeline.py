"""
Linha de produção: liga as estações e guarda cada etapa em disco.

Cada vídeo vira uma pasta em fabrica/producao/<id>/ com:
  estado.json  — tudo o que as estações produziram
  dossie.md    — pesquisa com fontes
  roteiro.md   — roteiro para revisar
  pacote.md    — pacote final para montar o vídeo (depois da aprovação)
"""

import json
import re
from datetime import datetime
from pathlib import Path

from . import estacoes
from .modelos import Checagem, Embalagem, Ideia, Roteiro
from .museus import buscar_imagens

PASTA = Path(__file__).parent / "producao"
HISTORICO = PASTA / "historico.json"
PAUTA_ATUAL = PASTA / "pauta_atual.json"


# ─── Estado em disco ─────────────────────────────────────────────────────────

def _ler(caminho: Path, padrao):
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else padrao


def _gravar(caminho: Path, dados) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def _pasta(vid: str) -> Path:
    return PASTA / vid


def carregar(vid: str) -> dict:
    estado = _ler(_pasta(vid) / "estado.json", None)
    if estado is None:
        raise FileNotFoundError(f"Produção '{vid}' não encontrada.")
    return estado


def salvar(estado: dict) -> None:
    _gravar(_pasta(estado["id"]) / "estado.json", estado)


def listar() -> list[dict]:
    if not PASTA.exists():
        return []
    estados = [_ler(p / "estado.json", None) for p in sorted(PASTA.iterdir()) if p.is_dir()]
    return [e for e in estados if e]


def historico() -> list[str]:
    return _ler(HISTORICO, [])


def _slug(texto: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")
    return s[:40] or "video"


# ─── Etapas ──────────────────────────────────────────────────────────────────

def nova_pauta(tema: str = "", quantidade: int = 5) -> list[Ideia]:
    ja_feitos = historico() + [e["ideia"]["titulo_provisorio"] for e in listar()]
    ideias = estacoes.gerar_pauta(ja_feitos, tema, quantidade)
    _gravar(PAUTA_ATUAL, [i.model_dump() for i in ideias])
    return ideias


def pauta_atual() -> list[Ideia]:
    return [Ideia(**i) for i in _ler(PAUTA_ATUAL, [])]


def produzir_roteiro(ideia: Ideia, avisar=print) -> dict:
    """Estações 2 a 4: pesquisa → roteiro → checagem → revisão automática."""
    vid = f"{datetime.now():%Y%m%d-%H%M}-{_slug(ideia.titulo_provisorio)}"
    estado = {"id": vid, "status": "pesquisando", "ideia": ideia.model_dump()}
    salvar(estado)

    avisar("🔎 Pesquisando (busca na web)...")
    dossie = estacoes.pesquisar(ideia)
    estado.update(dossie=dossie, status="escrevendo")
    (_pasta(vid) / "dossie.md").write_text(dossie, encoding="utf-8")
    salvar(estado)

    avisar("✍️ Escrevendo o roteiro...")
    roteiro = estacoes.escrever_roteiro(ideia, dossie)

    avisar("🧐 Checando fatos e frases genéricas...")
    checagem = estacoes.checar_roteiro(roteiro, dossie)
    if checagem.problemas:
        avisar(f"🛠️ Corrigindo {len(checagem.problemas)} ponto(s) apontados na checagem...")
        roteiro = estacoes.revisar_roteiro(roteiro, dossie, checagem=checagem)
        checagem = estacoes.checar_roteiro(roteiro, dossie)

    _registrar_roteiro(estado, roteiro, checagem)
    return estado


def refazer_roteiro(vid: str, feedback: str, avisar=print) -> dict:
    """Aplica o seu feedback ao roteiro e checa de novo."""
    estado = carregar(vid)
    roteiro = Roteiro(**estado["roteiro"])
    avisar("🛠️ Aplicando seu feedback...")
    roteiro = estacoes.revisar_roteiro(roteiro, estado["dossie"], feedback=feedback)
    avisar("🧐 Checando de novo...")
    checagem = estacoes.checar_roteiro(roteiro, estado["dossie"])
    _registrar_roteiro(estado, roteiro, checagem)
    return estado


def aprovar(vid: str, avisar=print) -> Path:
    """Estações 6 e 8: imagens dos museus + embalagem → pacote.md."""
    estado = carregar(vid)
    roteiro = Roteiro(**estado["roteiro"])

    avisar("📦 Criando títulos, thumbnails e descrição...")
    embalagem = estacoes.embalar(roteiro)

    avisar("🖼️ Procurando imagens em domínio público nos museus...")
    imagens = buscar_imagens(roteiro.obras_citadas)

    estado.update(embalagem=embalagem.model_dump(), imagens=imagens, status="aprovado")
    salvar(estado)

    hist = historico()
    if roteiro.titulo_provisorio not in hist:
        _gravar(HISTORICO, hist + [roteiro.titulo_provisorio])

    caminho = _pasta(vid) / "pacote.md"
    caminho.write_text(_pacote_md(estado, roteiro, embalagem, imagens), encoding="utf-8")
    return caminho


# ─── Saídas em markdown ──────────────────────────────────────────────────────

def _registrar_roteiro(estado: dict, roteiro: Roteiro, checagem: Checagem) -> None:
    estado.update(roteiro=roteiro.model_dump(), checagem=checagem.model_dump(), status="aguardando_revisao")
    salvar(estado)
    (_pasta(estado["id"]) / "roteiro.md").write_text(roteiro_md(roteiro, checagem), encoding="utf-8")


def _narracao(roteiro: Roteiro) -> str:
    return "\n\n".join(s.narracao for s in roteiro.secoes)


def roteiro_md(roteiro: Roteiro, checagem: Checagem) -> str:
    palavras = len(_narracao(roteiro).split())
    linhas = [
        f"# {roteiro.titulo_provisorio}",
        f"*{palavras} palavras ≈ {palavras / 150:.0f} min de narração*",
        "",
        "## Checagem",
        f"{'✅ Aprovado' if checagem.aprovado else '⚠️ Com pendências'} — {checagem.resumo}",
    ]
    for p in checagem.problemas:
        linhas.append(f"- **[{p.gravidade}]** \"{p.trecho[:120]}\" → {p.problema}")
    if checagem.frases_genericas:
        linhas.append(f"- Frases genéricas: {', '.join(checagem.frases_genericas)}")

    linhas += ["", "## Roteiro"]
    for s in roteiro.secoes:
        linhas += [f"### {s.titulo}", f"*Visual: {s.sugestao_visual}*", "", s.narracao, ""]

    linhas += [
        "## Marcações",
        f"- **O detalhe que ninguém vê:** {roteiro.momento_detalhe}",
        f"- **Inserção das mãos desenhando:** {roteiro.momento_maos}",
        f"- **Flash final:** {roteiro.flash_final}",
        f"- **Pergunta para os comentários:** {roteiro.pergunta_comentarios}",
        "", "## Fontes", *[f"- {f}" for f in roteiro.fontes],
    ]
    return "\n".join(linhas)


def _pacote_md(estado: dict, roteiro: Roteiro, emb: Embalagem, imagens: list[dict]) -> str:
    linhas = [
        f"# Pacote de produção — {roteiro.titulo_provisorio}",
        f"Série: {estado['ideia']['serie']}  ·  ID: {estado['id']}",
        "",
        "## 1. Títulos (escolha um)", *[f"- {t}" for t in emb.titulos],
        "", "## 2. Thumbnails",
        *[f"- **\"{t.texto}\"** — {t.visual}" for t in emb.thumbnails],
        "", "## 3. Narração (colar no ElevenLabs)", "", "```", _narracao(roteiro), "```",
        "", "## 4. Roteiro de montagem",
    ]
    for i, s in enumerate(roteiro.secoes, 1):
        linhas.append(f"{i}. **{s.titulo}** — {s.sugestao_visual}")
    linhas += [
        f"- 🔍 Detalhe que ninguém vê: {roteiro.momento_detalhe}",
        f"- ✋ Gravar suas mãos desenhando: {roteiro.momento_maos}",
        f"- 🖋️ Flash final (desenhar): {roteiro.flash_final}",
        "", "## 5. Imagens encontradas (domínio público)",
    ]
    for item in imagens:
        linhas.append(f"### {item['obra']}")
        if item["imagens"]:
            for im in item["imagens"]:
                linhas.append(f"- {im['museu']}: {im['titulo']} — {im['artista']} · [imagem]({im['imagem']}) · [página]({im['pagina']})")
        else:
            linhas.append("- Nada nos acervos do Met e do Art Institute of Chicago.")
        linhas.append(f"- [Buscar no Wikimedia Commons]({item['commons']}) (confira a licença)")

    linhas += [
        "", "## 6. Descrição do YouTube", "", "```", emb.descricao, "```",
        "", "## 7. Tags", ", ".join(emb.tags),
        "", "## 8. Comentário fixado", "", "```", emb.comentario_fixado, "```",
        "", "## 9. Checklist antes de publicar",
        f"- [ ] Rótulo de conteúdo alterado/sintético: **{'MARCAR' if emb.precisa_rotulo_ia else 'não precisa'}** — {emb.motivo_rotulo}",
        "- [ ] Assisti o vídeo inteiro",
        "- [ ] Inserção das mãos e flash final estão no vídeo",
        "- [ ] Capítulos preenchidos na descrição",
        "- [ ] Música licenciada (Epidemic/Audio Library)",
    ]
    return "\n".join(linhas)
