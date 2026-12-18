"""
Checagem anti-junk — feita por código, sem IA.

O agente de checagem é um modelo revisando texto de outro modelo, e deixa passar
justamente os vícios que ele mesmo tem. Esta checagem conta esses vícios de forma
mecânica e compara o roteiro novo com todos os roteiros anteriores do mesmo canal:

  1. Frases proibidas do guia de estilo e frases feitas de IA.
  2. Vocabulário de IA (densidade de palavras como "delve", "pivotal", "fascinante").
  3. Atribuição vaga ("studies show", "especialistas dizem") — num documentário, diga quem.
  4. Vícios de construção: "não é X, é Y", perguntas empilhadas, "Imagine...",
     travessões, adjetivos de clima, trios dramáticos, análise pendurada em "-ing".
  5. Ritmo monótono (todas as frases do mesmo tamanho) e frase de efeito no fecho.
  6. Repetição entre vídeos: trechos copiados e ganchos parecidos — é o que o
     YouTube chama de conteúdo "repetitivo / produzido em massa".

Listas e regras em inglês adaptadas de projetos MIT (créditos em LICENSES-terceiros.md):
  - slop-guard, de Eric W. Tramel — palavras, frases, "setup/resolution", ritmo, fecho.
  - ai-slop-detector, da FeedHive — taxonomia usada em CHECKLIST_JULGAMENTO.
As listas em português são próprias, feitas por analogia.

Os limites abaixo são pontos de partida. Se a checagem reclamar demais ou de menos,
ajuste os números.
"""

import re
import statistics

from .estilo import FRASES_PROIBIDAS

# Ocorrências toleradas a cada 1.000 palavras de narração.
LIMITES = {
    "nao_x_e_y": 1.0,
    "perguntas": 12.0,
    "travessoes": 6.0,
    "adjetivos_clima": 3.0,
    "fragmentos": 3.0,
    "palavras_ia": 4.0,
    "analise_ing": 2.0,
}
RITMO_CV_MINIMO = 0.3      # variação do tamanho das frases (desvio/média); abaixo disso = monótono
RITMO_MIN_FRASES = 5

# ─── Vocabulário de IA ───────────────────────────────────────────────────────
# Inglês: base do slop-guard + FeedHive, sem as palavras legítimas num canal de arte
# (landscape, authenticity, narrative, spectrum, stylistic...).
PALAVRAS_IA = {
    "en": [
        "crucial", "groundbreaking", "pivotal", "paramount", "seamless", "holistic", "multifaceted",
        "meticulous", "meticulously", "profound", "profoundly", "invaluable", "noteworthy",
        "game-changing", "revolutionary", "pioneering", "visionary", "formidable", "quintessential",
        "unparalleled", "breathtaking", "captivating", "nestled", "robust", "innovative",
        "cutting-edge", "impactful", "intricate", "vibrant", "bustling",
        "delve", "delves", "delved", "delving", "embark", "embrace", "elevate", "foster", "harness",
        "unleash", "unlock", "orchestrate", "transcend", "navigate", "underscore", "underscores",
        "showcase", "showcases", "leverage", "reshape",
        "tapestry", "paradigm", "testament", "nexus", "symphony", "odyssey", "pinnacle", "realm",
        "intricacies", "interestingly", "remarkably", "surprisingly", "fascinatingly", "subtly",
        "truly", "incredibly",
    ],
    "pt": [
        "crucial", "inegável", "inegavelmente", "notável", "emblemático", "emblemática", "impactante",
        "deslumbrante", "cativante", "fascinante", "intrigante", "inigualável", "incomparável",
        "revolucionário", "revolucionária", "visionário", "visionária", "meticuloso", "meticulosa",
        "meticulosamente", "profundamente", "verdadeiramente", "incrivelmente", "curiosamente",
        "surpreendentemente", "tapeçaria", "paradigma", "testemunho", "odisseia", "ápice",
        "jornada", "alavancar", "potencializar", "transcender", "ressaltar", "ressalta",
        "evidencia", "evidenciando", "sublinha", "sublinhando",
    ],
}

# ─── Frases feitas (qualquer ocorrência é alerta) ───────────────────────────
FRASES_IA = {
    "en": [
        "it's worth noting", "it's important to note", "this is where things get interesting",
        "this is where it gets interesting", "here's the thing", "at the end of the day",
        "something shifted", "everything changed", "this changes everything", "let's break this down",
        "let's dive in", "without further ado", "you might be wondering", "the obvious question is",
        "in other words", "to put it simply", "what this means is", "the takeaway is",
        "the bottom line is", "in summary", "in conclusion", "the truth is", "the reality is",
        "the hard truth", "what nobody tells you", "the part most people miss",
        "only time will tell", "when all is said and done", "lens through which", "remains essential",
    ],
    "pt": [
        "vale destacar", "vale notar", "é importante notar", "é importante destacar",
        "é aqui que as coisas ficam interessantes", "é aqui que a coisa fica interessante",
        "no fim das contas", "no final do dia", "algo mudou", "tudo mudou", "isso muda tudo",
        "vamos lá", "sem mais delongas", "você deve estar se perguntando", "a pergunta óbvia é",
        "em outras palavras", "em resumo", "em conclusão", "resumindo", "a verdade é que",
        "a realidade é que", "o que ninguém te conta", "o que ninguém conta", "só o tempo dirá",
        "dito isso", "nesse sentido",
    ],
}

# ─── Atribuição vaga (num documentário, diga quem disse) ─────────────────────
ATRIBUICAO_VAGA = {
    "en": [
        "some critics argue", "many believe", "experts suggest", "experts say", "studies show",
        "some argue", "it is widely believed", "research suggests", "historians believe",
        "historians say", "many say", "some say", "it is said that",
    ],
    "pt": [
        "estudos mostram", "especialistas dizem", "especialistas afirmam", "muitos acreditam",
        "alguns dizem", "há quem diga", "segundo especialistas", "historiadores acreditam",
        "historiadores dizem", "dizem que", "acredita-se que", "pesquisas indicam",
    ],
}

PADROES = {
    "en": {
        # "setup/resolution" do slop-guard: "This isn't X. It's Y." / "It's not X, it's Y."
        "nao_x_e_y": (
            r"\b(?:this|that|these|those|it|they|we)\s+(?:isn't|aren't|wasn't|weren't|is\s+not|are\s+not"
            r"|was\s+not|were\s+not)\b.{0,80}[.;:,—]\s*(?:it's|they're|that's|it\s+is|it\s+was|this\s+is"
            r"|the\s+real|the\s+actual|instead|rather)"
            r"|\b(?:it's|that's|this\s+is|they're)\s+not\b.{0,80}[.;:,—]\s*(?:it's|they're|that's|it\s+is"
            r"|it\s+was|this\s+is|the\s+real|the\s+actual|instead|rather)"
            r"|\bnot (?:just|only|merely) [^.!?\n]{1,60}, but\b"
        ),
        "imagine": r"(?:^|[.!?]\s+)(?:now,? )?(?:imagine|picture this|what if i told you)\b",
        "adjetivos_clima": r"\b(?:haunting|chilling|eerie|macabre|sinister|spine-chilling|bone-chilling|unsettling)\b",
        # FeedHive S-12: frase que termina explicando o próprio sentido com um "-ing".
        "analise_ing": r", (?:highlighting|underscoring|reflecting|showcasing|emphasizing|revealing|signaling"
                       r"|signalling|cementing|marking|illustrating|demonstrating|symbolizing) \w+",
    },
    "pt": {
        "nao_x_e_y": r"\bn[ãa]o (?:[ée]|era|foi) (?:s[óo] |apenas |somente |sobre )?[^.?!]{1,60}[,;—-]+ ?(?:[ée]|era|foi|mas)\b"
                     r"|\bn[ãa]o (?:s[óo]|apenas|somente) [^.?!]{1,60}, mas\b",
        "imagine": r"(?:^|[.!?]\s+)(?:agora,? )?imagine\b",
        "adjetivos_clima": r"\b(?:arrepiante|sombri[oa]s?|macabr[oa]s?|perturbador(?:a|es)?|sinistr[oa]s?|assombros[oa]s?)\b",
        "analise_ing": r", (?:evidenciando|ressaltando|sublinhando|refletindo|demonstrando|revelando"
                       r"|simbolizando|marcando|consolidando|mostrando) \w+",
    },
}

# Fecho aforístico (slop-guard): a última frase bate em 2+ destes padrões.
FECHO = {
    "en": [r"^sometimes\b", r"\bisn't\b.{1,40}\bit's\b", r"\bnot\b.{1,30}\bit's\b.{1,40}$",
           r"^the (?:real|true|actual|biggest|greatest|most important)\b",
           r"^(?:in the end|ultimately|at the end of the day)\b",
           r"\bwe (?:bring|carry|create|make|build|choose)\b", r"^that's (?:the |what |where |why |how )",
           r"^it (?:all )?(?:comes|boils) down to\b"],
    "pt": [r"^às vezes\b", r"\bnão [ée]\b.{1,40}\b[ée]\b", r"^(?:o|a) (?:verdadeir[oa]|real|maior)\b",
           r"^(?:no fim|no final|afinal)\b", r"\b(?:carregamos|criamos|escolhemos|construímos)\b",
           r"^(?:é isso|foi isso) que\b", r"^tudo se resume\b"],
}

NOMES = {
    "frases_proibidas": "frases proibidas do guia",
    "frases_ia": "frases feitas de IA",
    "atribuicao_vaga": "atribuição vaga (diga QUEM disse)",
    "palavras_ia": "vocabulário de IA",
    "nao_x_e_y": 'construção "não é X, é Y"',
    "imagine": 'abertura com "Imagine..."',
    "perguntas": "perguntas retóricas",
    "travessoes": "travessões",
    "adjetivos_clima": "adjetivos de clima no lugar de fato",
    "fragmentos": "fragmentos dramáticos (\"Frio. Escuro. Silêncio.\")",
    "analise_ing": "frase que explica o próprio sentido no final (\", revealing...\" / \", evidenciando...\")",
}

# Padrões que só um leitor percebe (taxonomia FeedHive). Vão para a checagem feita pelo modelo.
CHECKLIST_JULGAMENTO = """Also flag these AI-writing patterns (they need judgment, so the code check cannot catch them):
- Importance puffery: "marks a pivotal moment", "a turning point in history" without showing why.
- Smoothing the specific: a sharp fact replaced by a generic description.
- Made-up specifics: numbers, names, quotes or details not in the dossier (= 'grave').
- Telling instead of showing: labeling something "shocking", "surprising", "fascinating" instead of showing the fact.
- Fake-profound lines that sound deep and mean nothing concrete.
- Rhetorical question immediately answered by the narrator ("Why? Because...") used as a habit.
- Colon reveal used as a habit ("And the culprit: ...").
- Faux insight: "what nobody tells you", "the part everyone misses".
- Rule of three by reflex: lists of exactly three adjectives or phrases, again and again.
- Synonym cycling: rotating names for the same person or painting to avoid repetition.
- Cute or stacked metaphors: abstract things doing human actions, two images in one sentence.
- Superficial balance: every point gets a "however" so the narrator never commits.
- Mic-drop ending: a final tidy one-liner generalization instead of a concrete detail or the verdict."""


def _palavras(texto: str) -> list[str]:
    return re.findall(r"[\wÀ-ÿ'-]+", texto.lower())


def _frases(texto: str) -> list[str]:
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+", texto) if f.strip()]


def _shingles(palavras: list[str], n: int = 8) -> set[tuple]:
    return {tuple(palavras[i:i + n]) for i in range(len(palavras) - n + 1)}


def _presentes(lista: list[str], baixo: str) -> list[str]:
    return sorted({f for f in lista if re.search(rf"(?<![\wÀ-ÿ]){re.escape(f)}(?![\wÀ-ÿ])", baixo)})


def analisar(narracao: str, idioma: str, anteriores: dict[str, str] | None = None) -> list[str]:
    """Devolve a lista de alertas (vazia = limpo). `anteriores` = {titulo: narração} do mesmo canal."""
    alertas: list[str] = []
    baixo = narracao.lower().replace("’", "'")
    palavras = _palavras(baixo)
    por_mil = 1000 / max(len(palavras), 1)
    frases = _frases(narracao)

    # 1 e 3. Listas de tolerância zero.
    for chave, lista in (("frases_proibidas", FRASES_PROIBIDAS[idioma]),
                         ("frases_ia", FRASES_IA[idioma]),
                         ("atribuicao_vaga", ATRIBUICAO_VAGA[idioma])):
        achadas = _presentes(lista, baixo)
        if achadas:
            alertas.append(f"{NOMES[chave]}: {', '.join(achadas)}")

    # 2 e 4. Densidades.
    p = PADROES[idioma]
    vocab = set(PALAVRAS_IA[idioma])
    contagens = {
        "palavras_ia": [w for w in palavras if w in vocab],
        "nao_x_e_y": [m.group(0) for m in re.finditer(p["nao_x_e_y"], baixo)],
        "perguntas": [f for f in frases if f.endswith("?")],
        "travessoes": re.findall(r"—|\s–\s|\s-\s", narracao),
        "adjetivos_clima": re.findall(p["adjetivos_clima"], baixo),
        "fragmentos": re.findall(r"(?:\b[\wÀ-ÿ']+(?: [\wÀ-ÿ']+)?\. ){2}[\wÀ-ÿ']+(?: [\wÀ-ÿ']+)?\.", narracao),
        "analise_ing": [m.group(0) for m in re.finditer(p["analise_ing"], baixo)],
    }
    for chave, itens in contagens.items():
        taxa = len(itens) * por_mil
        if taxa > LIMITES[chave]:
            if chave == "palavras_ia":
                exemplo = f" — {', '.join(sorted(set(itens))[:8])}"
            elif chave == "travessoes":
                exemplo = ""
            else:
                exemplo = f' — ex.: "{str(itens[0]).strip()[:80]}"'
            alertas.append(f"{NOMES[chave]}: {len(itens)} ({taxa:.1f} por mil palavras; limite {LIMITES[chave]:g}){exemplo}")

    if re.search(p["imagine"], baixo):
        alertas.append(NOMES["imagine"])

    # 5. Ritmo e fecho.
    if len(frases) >= RITMO_MIN_FRASES:
        tamanhos = [len(_palavras(f)) for f in frases]
        cv = statistics.pstdev(tamanhos) / max(statistics.mean(tamanhos), 1)
        if cv < RITMO_CV_MINIMO:
            alertas.append(f"ritmo monótono: as frases têm quase todas o mesmo tamanho (variação {cv:.2f}; mínimo {RITMO_CV_MINIMO})")
        ultima = frases[-1].lower().replace("’", "'")
        if sum(1 for pad in FECHO[idioma] if re.search(pad, ultima)) >= 2:
            alertas.append(f'fecho com frase de efeito genérica: "{frases[-1][:80]}" — termine num detalhe concreto ou no veredito')

    # 6. Repetição entre vídeos do mesmo canal.
    if anteriores:
        minhas = _shingles(palavras)
        gancho = set(_palavras(" ".join(frases[:2])))
        for titulo, outra in anteriores.items():
            comuns = minhas & _shingles(_palavras(outra.lower()))
            if len(comuns) >= 3:
                trecho = " ".join(next(iter(comuns)))
                alertas.append(f'trechos repetidos de "{titulo}": {len(comuns)} sequências de 8 palavras — ex.: "{trecho}"')
            gancho_outro = set(_palavras(" ".join(_frases(outra)[:2])))
            if gancho and gancho_outro:
                parecido = len(gancho & gancho_outro) / len(gancho | gancho_outro)
                if parecido > 0.4:
                    alertas.append(f'gancho parecido com o de "{titulo}" ({parecido:.0%} das palavras em comum)')

    return alertas
