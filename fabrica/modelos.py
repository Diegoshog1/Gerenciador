"""Formatos estruturados (JSON validado) que os agentes devolvem."""

from typing import List, Literal
from pydantic import BaseModel, Field

Serie = Literal["ART CRIMES", "CURSED PAINTINGS", "THE DETAIL NOBODY SEES", "INK HISTORY"]


class Ideia(BaseModel):
    titulo_provisorio: str = Field(description="Working title, in the channel's language")
    serie: Serie
    gancho: str = Field(description="The cold-open hook in one or two sentences, in the channel's language")
    por_que_funciona: str = Field(description="Why this would perform, in Brazilian Portuguese")
    obras_principais: List[str] = Field(description="Main artworks involved: 'Title — Artist'")


class ListaIdeias(BaseModel):
    ideias: List[Ideia]


class Secao(BaseModel):
    titulo: str = Field(description="Internal section name (not read aloud)")
    narracao: str = Field(description="Exact narration text in the channel's language, written for the ear")
    sugestao_visual: str = Field(description="What should be on screen, for the editor")


class Roteiro(BaseModel):
    titulo_provisorio: str
    secoes: List[Secao]
    momento_detalhe: str = Field(description="Which section holds 'the detail nobody sees' and what the detail is")
    momento_maos: str = Field(description="Where the hands-sketching insert goes and what is sketched")
    flash_final: str = Field(description="Description of the closing tattoo-flash reimagining")
    pergunta_comentarios: str
    obras_citadas: List[str] = Field(description="Every artwork shown on screen: 'Title — Artist'")
    fontes: List[str] = Field(description="Sources used (URLs or references) from the research dossier")


class Problema(BaseModel):
    trecho: str = Field(description="Exact excerpt of the script with the problem")
    problema: str = Field(description="What is wrong, in Brazilian Portuguese")
    gravidade: Literal["grave", "media", "leve"]
    correcao: str = Field(description="Suggested fix, in the script's language")


class Checagem(BaseModel):
    aprovado: bool = Field(description="True only if there is no 'grave' problem")
    problemas: List[Problema]
    frases_genericas: List[str] = Field(description="Banned or generic-AI phrases found in the script")
    resumo: str = Field(description="Two-line summary of the review, in Brazilian Portuguese")


class ConceitoThumb(BaseModel):
    texto: str = Field(description="Max 3 words shown on the thumbnail")
    visual: str = Field(description="Visual description in the two-ink tattoo-flash style")


class Embalagem(BaseModel):
    titulos: List[str] = Field(description="3 title options, under 70 characters, no clickbait lies")
    thumbnails: List[ConceitoThumb]
    descricao: str = Field(description="YouTube description in the channel's language, with sources and chapters placeholder")
    tags: List[str]
    comentario_fixado: str = Field(description="Pinned comment in the channel's language, with sources and the question")
    precisa_rotulo_ia: bool = Field(description="True if the planned visuals include realistic AI-generated scenes")
    motivo_rotulo: str = Field(description="Why the AI label is or is not needed, in Brazilian Portuguese")
