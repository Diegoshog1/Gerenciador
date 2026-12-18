"""
Estação 6 (parcial): procura imagens em domínio público nos acervos abertos dos museus.

- The Met (collectionapi.metmuseum.org) — sem chave.
- Art Institute of Chicago (api.artic.edu) — sem chave.
Para obras que estão em outros museus (Louvre, Prado, Uffizi...), gera um link de
busca no Wikimedia Commons — lá é preciso conferir a licença de cada imagem.
"""

from urllib.parse import quote_plus

import requests

TIMEOUT = 15
HEADERS = {"User-Agent": "fabrica-canal/1.0"}


def _met(consulta: str, limite: int = 2) -> list[dict]:
    try:
        r = requests.get(
            "https://collectionapi.metmuseum.org/public/collection/v1/search",
            params={"q": consulta, "hasImages": "true"}, headers=HEADERS, timeout=TIMEOUT,
        )
        ids = (r.json().get("objectIDs") or [])[:6]
    except (requests.RequestException, ValueError):
        return []

    achados = []
    for obj_id in ids:
        try:
            o = requests.get(
                f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{obj_id}",
                headers=HEADERS, timeout=TIMEOUT,
            ).json()
        except (requests.RequestException, ValueError):
            continue
        if o.get("isPublicDomain") and o.get("primaryImage"):
            achados.append({
                "museu": "The Met",
                "titulo": o.get("title", ""),
                "artista": o.get("artistDisplayName", ""),
                "imagem": o["primaryImage"],
                "pagina": o.get("objectURL", ""),
            })
        if len(achados) >= limite:
            break
    return achados


def _aic(consulta: str, limite: int = 2) -> list[dict]:
    try:
        r = requests.get(
            "https://api.artic.edu/api/v1/artworks/search",
            params={
                "q": consulta, "limit": 6,
                "fields": "id,title,artist_display,image_id,is_public_domain",
            },
            headers=HEADERS, timeout=TIMEOUT,
        )
        dados = r.json().get("data", [])
    except (requests.RequestException, ValueError):
        return []

    achados = []
    for o in dados:
        if o.get("is_public_domain") and o.get("image_id"):
            achados.append({
                "museu": "Art Institute of Chicago",
                "titulo": o.get("title", ""),
                "artista": o.get("artist_display", ""),
                "imagem": f"https://www.artic.edu/iiif/2/{o['image_id']}/full/1686,/0/default.jpg",
                "pagina": f"https://www.artic.edu/artworks/{o['id']}",
            })
        if len(achados) >= limite:
            break
    return achados


def buscar_imagens(obras: list[str]) -> list[dict]:
    """Para cada obra ('Título — Artista'), devolve imagens encontradas e um link de busca extra."""
    resultado = []
    for obra in obras:
        consulta = " ".join(obra.replace("—", " ").replace("-", " ").split())
        resultado.append({
            "obra": obra,
            "imagens": _met(consulta) + _aic(consulta),
            "commons": f"https://commons.wikimedia.org/w/index.php?search={quote_plus(consulta)}&title=Special:MediaSearch&type=image",
        })
    return resultado
