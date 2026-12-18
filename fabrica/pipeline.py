"""
Linha de produção: liga as estações e guarda cada etapa em disco.

Cada vídeo vira uma pasta em fabrica/producao/<id>/ com:
  estado.json     — tudo o que as estações produziram
  dossie.md       — pesquisa com fontes (serve para os dois idiomas)
  roteiro_en.md   — roteiro do canal em inglês      (roteiro_pt.md para o canal brasileiro)
  pacote_en.md    — pacote final do canal em inglês (pacote_pt.md para o canal brasileiro)

Dois caminhos:
  • Episódio do canal em inglês  → aprovado → (opcional) versão adaptada para o canal brasileiro
  • Episódio exclusivo brasileiro → escrito direto em português
"""

import json
import re
from datetime import datetime
from pathlib import Path

from . import antijunk, estacoes
from .modelos import Checagem, Embalagem, Ideia, Roteiro
from .museus import buscar_imagens

PASTA = Path(__file__).parent / "producao"
HISTORICO = PASTA / "historico.json"
PAUTAS = {"en": PASTA / "pauta_atual.json", "pt": PASTA / "pauta_br.json"}
IDIOMAS = ("en", "pt")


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


def resumo_status(estado: dict) -> str:
    partes = [f"{i.upper()}: {v['status']}" for i, v in estado.get("versoes", {}).items()]
    return " · ".join(partes) or estado.get("status", "?")


def historico() -> list[str]:
    return _ler(HISTORICO, [])


def _slug(texto: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")
    return s[:30] or "video"


def caminho_roteiro(vid: str, idioma: str) -> Path:
    return _pasta(vid) / f"roteiro_{idioma}.md"


def caminho_pacote(vid: str, idioma: str) -> Path:
    return _pasta(vid) / f"pacote_{idioma}.md"


# ─── Etapas ──────────────────────────────────────────────────────────────────

def nova_pauta(tema: str = "", quantidade: int = 5, idioma: str = "en") -> list[Ideia]:
    ja_feitos = historico() + [e["ideia"]["titulo_provisorio"] for e in listar()]
    ideias = estacoes.gerar_pauta(ja_feitos, tema, quantidade, idioma)
    _gravar(PAUTAS[idioma], [i.model_dump() for i in ideias])
    return ideias


def pauta_atual(idioma: str = "en") -> list[Ideia]:
    return [Ideia(**i) for i in _ler(PAUTAS[idioma], [])]


def _narracoes_anteriores(idioma: str, excluir: str) -> dict[str, str]:
    """Narrações dos outros vídeos do mesmo canal, para a checagem de repetição."""
    anteriores = {}
    for e in listar():
        versao = e.get("versoes", {}).get(idioma, {})
        if e["id"] != excluir and "roteiro" in versao:
            r = Roteiro(**versao["roteiro"])
            anteriores[r.titulo_provisorio] = _narracao(r)
    return anteriores


def _checar_e_corrigir(vid: str, roteiro: Roteiro, dossie: str, idioma: str, avisar) -> tuple[Roteiro, Checagem, list[str]]:
    """Checagem do modelo + checagem anti-junk por código; uma rodada de correção automática."""
    anteriores = _narracoes_anteriores(idioma, vid)
    avisar("🧐 Checando fatos, frases genéricas e repetição...")
    checagem = estacoes.checar_roteiro(roteiro, dossie, idioma)
    alertas = antijunk.analisar(_narracao(roteiro), idioma, anteriores)
    if checagem.problemas or alertas:
        avisar(f"🛠️ Corrigindo {len(checagem.problemas)} ponto(s) da checagem e {len(alertas)} alerta(s) anti-junk...")
        roteiro = estacoes.revisar_roteiro(roteiro, dossie, checagem=checagem, idioma=idioma, alertas=alertas)
        checagem = estacoes.checar_roteiro(roteiro, dossie, idioma)
        alertas = antijunk.analisar(_narracao(roteiro), idioma, anteriores)
    return roteiro, checagem, alertas


def produzir_roteiro(ideia: Ideia, avisar=print, idioma: str = "en") -> dict:
    """Estações 2 a 4: pesquisa → roteiro → checagem → revisão automática."""
    vid = f"{datetime.now():%Y%m%d-%H%M}-{_slug(ideia.titulo_provisorio)}"
    estado = {"id": vid, "idioma_original": idioma, "ideia": ideia.model_dump(),
              "versoes": {idioma: {"status": "pesquisando"}}}
    salvar(estado)

    avisar("🔎 Pesquisando (busca na web)...")
    dossie = estacoes.pesquisar(ideia, idioma)
    estado["dossie"] = dossie
    (_pasta(vid) / "dossie.md").write_text(dossie, encoding="utf-8")
    estado["versoes"][idioma]["status"] = "escrevendo"
    salvar(estado)

    avisar("✍️ Escrevendo o roteiro...")
    roteiro = estacoes.escrever_roteiro(ideia, dossie, idioma)
    roteiro, checagem, alertas = _checar_e_corrigir(vid, roteiro, dossie, idioma, avisar)
    _registrar_roteiro(estado, idioma, roteiro, checagem, alertas)
    return estado


def adaptar_para_pt(vid: str, avisar=print) -> dict:
    """Cria a versão do canal brasileiro a partir do roteiro em inglês aprovado."""
    estado = carregar(vid)
    en = estado["versoes"].get("en")
    if not en or en["status"] != "aprovado":
        raise RuntimeError("Aprove o roteiro em inglês antes de gerar a versão em português.")
    if "pt" in estado["versoes"]:
        raise RuntimeError("A versão em português deste vídeo já existe.")

    estado["versoes"]["pt"] = {"status": "adaptando"}
    salvar(estado)
    avisar("🇧🇷 Adaptando o roteiro para o canal em português...")
    roteiro = estacoes.adaptar_para_pt(Roteiro(**en["roteiro"]), estado["dossie"])
    roteiro, checagem, alertas = _checar_e_corrigir(vid, roteiro, estado["dossie"], "pt", avisar)
    _registrar_roteiro(estado, "pt", roteiro, checagem, alertas)
    return estado


def refazer_roteiro(vid: str, feedback: str, avisar=print, idioma: str = "en") -> dict:
    """Aplica o seu feedback ao roteiro de um idioma e checa de novo."""
    estado = carregar(vid)
    roteiro = Roteiro(**estado["versoes"][idioma]["roteiro"])
    avisar("🛠️ Aplicando seu feedback...")
    roteiro = estacoes.revisar_roteiro(roteiro, estado["dossie"], feedback=feedback, idioma=idioma)
    avisar("🧐 Checando de novo...")
    checagem = estacoes.checar_roteiro(roteiro, estado["dossie"], idioma)
    alertas = antijunk.analisar(_narracao(roteiro), idioma, _narracoes_anteriores(idioma, vid))
    _registrar_roteiro(estado, idioma, roteiro, checagem, alertas)
    return estado


def aprovar(vid: str, avisar=print, idioma: str = "en") -> Path:
    """Estações 6 e 8: imagens dos museus + embalagem → pacote_<idioma>.md."""
    estado = carregar(vid)
    versao = estado["versoes"][idioma]
    roteiro = Roteiro(**versao["roteiro"])

    avisar("📦 Criando títulos, thumbnails e descrição...")
    embalagem = estacoes.embalar(roteiro, idioma)

    # As imagens servem para os dois idiomas: só busca uma vez.
    if "imagens" not in estado:
        avisar("🖼️ Procurando imagens em domínio público nos museus...")
        estado["imagens"] = buscar_imagens(roteiro.obras_citadas)

    versao.update(embalagem=embalagem.model_dump(), status="aprovado")
    salvar(estado)

    hist = historico()
    if roteiro.titulo_provisorio not in hist:
        _gravar(HISTORICO, hist + [roteiro.titulo_provisorio])

    caminho = caminho_pacote(vid, idioma)
    caminho.write_text(_pacote_md(estado, idioma, roteiro, embalagem, estado["imagens"]), encoding="utf-8")
    return caminho


# ─── Saídas em markdown ──────────────────────────────────────────────────────

BANDEIRA = {"en": "🇺🇸 Canal em inglês", "pt": "🇧🇷 Canal em português"}


def _registrar_roteiro(estado: dict, idioma: str, roteiro: Roteiro, checagem: Checagem,
                       alertas: list[str]) -> None:
    estado["versoes"][idioma] = {
        "status": "aguardando_revisao",
        "roteiro": roteiro.model_dump(),
        "checagem": checagem.model_dump(),
        "antijunk": alertas,
    }
    salvar(estado)
    caminho_roteiro(estado["id"], idioma).write_text(roteiro_md(roteiro, checagem, idioma, alertas), encoding="utf-8")


def _narracao(roteiro: Roteiro) -> str:
    return "\n\n".join(s.narracao for s in roteiro.secoes)


def roteiro_md(roteiro: Roteiro, checagem: Checagem, idioma: str = "en", alertas: list[str] | None = None) -> str:
    palavras = len(_narracao(roteiro).split())
    linhas = [
        f"# {roteiro.titulo_provisorio}",
        f"{BANDEIRA[idioma]} · *{palavras} palavras ≈ {palavras / 150:.0f} min de narração*",
        "",
        "## Checagem",
        f"{'✅ Aprovado' if checagem.aprovado else '⚠️ Com pendências'} — {checagem.resumo}",
    ]
    for p in checagem.problemas:
        linhas.append(f"- **[{p.gravidade}]** \"{p.trecho[:120]}\" → {p.problema}")
    if checagem.frases_genericas:
        linhas.append(f"- Frases genéricas: {', '.join(checagem.frases_genericas)}")

    linhas += ["", "## Anti-junk (checagem por código)"]
    if alertas:
        linhas += ["⚠️ Ainda sobrou depois da correção automática — corrija na revisão:", *[f"- {a}" for a in alertas]]
    else:
        linhas.append("✅ Limpo: sem frases proibidas, vícios de IA ou repetição de outros vídeos.")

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


def _pacote_md(estado: dict, idioma: str, roteiro: Roteiro, emb: Embalagem, imagens: list[dict]) -> str:
    narracao = ("## 3. Narração (gravar com a sua voz ou colar no ElevenLabs com a sua voz clonada)"
                if idioma == "pt" else "## 3. Narração (colar no ElevenLabs)")
    linhas = [
        f"# Pacote de produção — {roteiro.titulo_provisorio}",
        f"{BANDEIRA[idioma]} · Série: {estado['ideia']['serie']} · ID: {estado['id']}",
        "",
        "## 1. Títulos (escolha um)", *[f"- {t}" for t in emb.titulos],
        "", "## 2. Thumbnails",
        *[f"- **\"{t.texto}\"** — {t.visual}" for t in emb.thumbnails],
        "", narracao, "", "```", _narracao(roteiro), "```",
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
    if len(estado.get("versoes", {})) > 1:
        linhas.append("- [ ] Link para a versão do outro canal na descrição (opcional)")
    return "\n".join(linhas)
