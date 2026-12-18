"""Baixa do Wikimedia Commons as imagens de um roteiro de Short que ainda faltam.

Uso:
    python -m fabrica.shorts.baixar_imagens fabrica/shorts/parede_vazia.json

Lê o campo "commons" de cada imagem, baixa só o que não existe na pasta e
grava img/meta.json com licença, data e autor de cada arquivo. O Commons
limita downloads automáticos (erro 429): o script espera e tenta de novo.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import requests

API = "https://commons.wikimedia.org/w/api.php"
LARGURA_MAX = 2560
S = requests.Session()
S.headers["User-Agent"] = "fabrica-shorts/0.1 (python-requests)"


def _api(**p) -> dict:
    p["format"] = "json"
    for i in range(8):
        r = S.get(API, params=p, timeout=60)
        try:
            j = r.json()
            if "error" not in j:
                return j
        except ValueError:
            pass
        time.sleep(10 * (i + 1))
    raise RuntimeError("Commons não respondeu; tente mais tarde")


def _info(titulo: str) -> dict:
    r = _api(action="query", titles=titulo, prop="imageinfo",
             iiprop="url|size|extmetadata", iiurlwidth=LARGURA_MAX)
    pagina = next(iter(r["query"]["pages"].values()))
    ii = pagina["imageinfo"][0]
    m = ii["extmetadata"]
    limpa = lambda k: re.sub(r"<[^>]+>", "", m.get(k, {}).get("value", "")).strip()
    return {
        "url": ii["thumburl"] if ii["width"] > LARGURA_MAX else ii["url"],
        "licenca": limpa("LicenseShortName"),
        "data": limpa("DateTimeOriginal")[:40],
        "autor": limpa("Artist")[:120],
        "pagina": ii.get("descriptionurl", ""),
    }


def _baixa(url: str, destino: Path) -> bool:
    for i in range(8):
        r = S.get(url, timeout=120)
        if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
            destino.write_bytes(r.content)
            return True
        time.sleep(15 * (i + 1))
    return False


def baixar(spec_arq: Path) -> None:
    spec = json.loads(spec_arq.read_text(encoding="utf-8"))
    pasta = spec_arq.parent / spec["pasta_imagens"]
    pasta.mkdir(parents=True, exist_ok=True)
    meta_arq = pasta / "meta.json"
    meta = json.loads(meta_arq.read_text(encoding="utf-8")) if meta_arq.exists() else {}

    for nome, img in spec["imagens"].items():
        destino = pasta / img["arquivo"]
        if destino.exists() and nome in meta:
            print(f"ok      {nome}")
            continue
        info = _info(img["commons"])
        if not destino.exists():
            if not _baixa(info["url"], destino):
                print(f"FALHOU  {nome}: {img['commons']}")
                continue
        meta[nome] = {"arquivo": img["arquivo"], "commons": img["commons"], **info}
        print(f"baixou  {nome} ({info['licenca']})")
        time.sleep(3)

    meta_arq.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    baixar(Path(sys.argv[1]))
