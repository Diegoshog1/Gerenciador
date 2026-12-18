"""
Checagem anti-junk — feita por código, sem IA.

O agente de checagem é um modelo revisando texto de outro modelo, e deixa passar
justamente os vícios que ele mesmo tem. Esta checagem conta esses vícios de forma
mecânica e compara o roteiro novo com todos os roteiros anteriores do mesmo canal:

  1. Frases proibidas do guia de estilo.
  2. Vícios de texto de IA ("não é X, é Y", perguntas retóricas empilhadas,
     "Imagine...", travessões, adjetivos de clima, trios dramáticos).
  3. Repetição entre vídeos: trechos copiados e ganchos parecidos — é o que o
     YouTube chama de conteúdo "repetitivo / produzido em massa".

Os limites abaixo são pontos de partida. Se a checagem reclamar demais ou de menos,
ajuste os números.
"""

import re

from .estilo import FRASES_PROIBIDAS

# Ocorrências toleradas a cada 1.000 palavras de narração.
LIMITES = {
    "nao_x_e_y": 1.0,
    "perguntas": 12.0,
    "travessoes": 6.0,
    "adjetivos_clima": 3.0,
    "fragmentos": 3.0,
}

PADROES = {
    "en": {
        "nao_x_e_y": r"\b(?:it|this|that)(?:'s| is| was) not (?:just |only |about )?[^.?!]{1,60}[,;—-]+ ?(?:it'?s|it was|but)\b"
                     r"|\b(?:it|this|that) (?:is|was)n'?t (?:just |only |about )?[^.?!]{1,60}[,;—-]+ ?(?:it'?s|it was|but)\b"
                     r"|\bnot (?:just|only|merely) [^.?!]{1,60}, but\b",
        "imagine": r"(?:^|[.!?]\s+)(?:now,? )?(?:imagine|picture this)\b",
        "adjetivos_clima": r"\b(?:haunting|chilling|eerie|macabre|sinister|spine-chilling|bone-chilling|unsettling)\b",
    },
    "pt": {
        "nao_x_e_y": r"\bn[ãa]o (?:[ée]|era|foi) (?:s[óo] |apenas |somente |sobre )?[^.?!]{1,60}[,;—-]+ ?(?:[ée]|era|foi|mas)\b"
                     r"|\bn[ãa]o (?:s[óo]|apenas|somente) [^.?!]{1,60}, mas\b",
        "imagine": r"(?:^|[.!?]\s+)(?:agora,? )?imagine\b",
        "adjetivos_clima": r"\b(?:arrepiante|sombri[oa]s?|macabr[oa]s?|perturbador(?:a|es)?|sinistr[oa]s?|assombros[oa]s?)\b",
    },
}

NOMES = {
    "frases_proibidas": "frases proibidas",
    "nao_x_e_y": 'construção "não é X, é Y"',
    "imagine": 'abertura com "Imagine..."',
    "perguntas": "perguntas retóricas",
    "travessoes": "travessões",
    "adjetivos_clima": "adjetivos de clima no lugar de fato",
    "fragmentos": "fragmentos dramáticos (\"Frio. Escuro. Silêncio.\")",
}


def _palavras(texto: str) -> list[str]:
    return re.findall(r"[\wÀ-ÿ']+", texto.lower())


def _frases(texto: str) -> list[str]:
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+", texto) if f.strip()]


def _shingles(palavras: list[str], n: int = 8) -> set[tuple]:
    return {tuple(palavras[i:i + n]) for i in range(len(palavras) - n + 1)}


def analisar(narracao: str, idioma: str, anteriores: dict[str, str] | None = None) -> list[str]:
    """Devolve a lista de alertas (vazia = limpo). `anteriores` = {titulo: narração} do mesmo canal."""
    alertas: list[str] = []
    baixo = narracao.lower()
    n_palavras = max(len(_palavras(narracao)), 1)
    por_mil = 1000 / n_palavras

    # 1. Frases proibidas — qualquer ocorrência é alerta.
    achadas = sorted({f for f in FRASES_PROIBIDAS[idioma] if re.search(rf"\b{re.escape(f)}", baixo)})
    if achadas:
        alertas.append(f"{NOMES['frases_proibidas']}: {', '.join(achadas)}")

    # 2. Vícios de IA.
    p = PADROES[idioma]
    contagens = {
        "nao_x_e_y": [m.group(0) for m in re.finditer(p["nao_x_e_y"], baixo)],
        "perguntas": [f for f in _frases(narracao) if f.endswith("?")],
        "travessoes": re.findall(r"—|\s–\s|\s-\s", narracao),
        "adjetivos_clima": re.findall(p["adjetivos_clima"], baixo),
        "fragmentos": re.findall(r"(?:\b[\wÀ-ÿ']+(?: [\wÀ-ÿ']+)?\. ){2}[\wÀ-ÿ']+(?: [\wÀ-ÿ']+)?\.", narracao),
    }
    for chave, itens in contagens.items():
        taxa = len(itens) * por_mil
        if taxa > LIMITES[chave]:
            exemplo = f' — ex.: "{str(itens[0]).strip()[:80]}"' if chave != "travessoes" else ""
            alertas.append(f"{NOMES[chave]}: {len(itens)} ({taxa:.1f} por mil palavras; limite {LIMITES[chave]:g}){exemplo}")

    if re.search(p["imagine"], baixo):
        alertas.append(NOMES["imagine"])

    # 3. Repetição entre vídeos do mesmo canal.
    if anteriores:
        minhas = _shingles(_palavras(narracao))
        gancho = set(_palavras(" ".join(_frases(narracao)[:2])))
        for titulo, outra in anteriores.items():
            comuns = minhas & _shingles(_palavras(outra))
            if len(comuns) >= 3:
                trecho = " ".join(next(iter(comuns)))
                alertas.append(f'trechos repetidos de "{titulo}": {len(comuns)} sequências de 8 palavras — ex.: "{trecho}"')
            gancho_outro = set(_palavras(" ".join(_frases(outra)[:2])))
            if gancho and gancho_outro:
                parecido = len(gancho & gancho_outro) / len(gancho | gancho_outro)
                if parecido > 0.4:
                    alertas.append(f'gancho parecido com o de "{titulo}" ({parecido:.0%} das palavras em comum)')

    return alertas
