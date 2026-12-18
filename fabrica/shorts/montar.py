"""Montador de Shorts: roteiro (JSON) -> vídeo 9:16 pronto para subir.

Faz narração (Piper local ou um áudio seu, ex. da ElevenLabs), zoom e
movimento lento nas imagens, legenda palavra a palavra e mixagem de áudio.

Uso:
    python -m fabrica.shorts.montar fabrica/shorts/parede_vazia.json en
    python -m fabrica.shorts.montar fabrica/shorts/parede_vazia.json pt --audio narracao_eleven.mp3

Com --audio, o tempo de cada cena e das legendas é tirado do próprio áudio
(alinhamento com Whisper), então dá pra trocar a voz sem mexer no resto.
"""

from __future__ import annotations

import argparse
import difflib
import json
import math
import re
import subprocess
import sys
import tempfile
import unicodedata
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

AQUI = Path(__file__).resolve().parent
FONTES = AQUI / "fontes"
W, H = 1080, 1920
SEGURA_FINAL = 1.6  # segundos de imagem depois da última palavra


# ---------------------------------------------------------------- narração

def sem_tags(texto: str) -> str:
    """Tira as tags de áudio da ElevenLabs ([whispers] etc.)."""
    return re.sub(r"\[[^\]]+\]\s*", "", texto).strip()


def narrar_piper(cenas: list[dict], voz: Path, pasta: Path, velocidade: float) -> Path:
    from piper import PiperVoice, SynthesisConfig  # pacote piper-tts

    v = PiperVoice.load(str(voz))
    cfg = SynthesisConfig(length_scale=velocidade)
    taxa = v.config.sample_rate
    pedacos = []
    for c in cenas:
        tmp = pasta / "tmp_cena.wav"
        with wave.open(str(tmp), "wb") as w:
            v.synthesize_wav(sem_tags(c["texto"]), w, syn_config=cfg)
        with wave.open(str(tmp), "rb") as w:
            pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
        pedacos.append(pcm)
        pedacos.append(np.zeros(int(taxa * c.get("pausa", 0.35)), dtype=np.int16))
    saida = pasta / "narracao_bruta.wav"
    with wave.open(str(saida), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(taxa)
        w.writeframes(np.concatenate(pedacos).tobytes())
    return saida


def duracao(arq: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(arq)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


# ------------------------------------------------------------- alinhamento

def _norm(p: str) -> str:
    p = unicodedata.normalize("NFKD", p.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(ch for ch in p if not unicodedata.combining(ch)))


def alinhar(cenas: list[dict], audio: Path, idioma: str, modelo: str) -> list[dict]:
    """Devolve as palavras do roteiro com início/fim (s) e índice da cena.

    O texto vem do roteiro (grafia certa de nomes); o tempo vem do Whisper.
    """
    from faster_whisper import WhisperModel

    pcm = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(audio), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
        capture_output=True, check=True,
    ).stdout
    amostras = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    m = WhisperModel(modelo, device="cpu", compute_type="int8")
    segs, _ = m.transcribe(amostras, language=idioma, word_timestamps=True, vad_filter=False)
    ouvidas = [(w.word, w.start, w.end) for s in segs for w in s.words]

    roteiro = []
    for i, c in enumerate(cenas):
        for p in sem_tags(c["texto"]).split():
            if _norm(p):
                roteiro.append({"palavra": p, "cena": i, "ini": None, "fim": None})

    a = [_norm(r["palavra"]) for r in roteiro]
    b = [_norm(o[0]) for o in ouvidas]
    for bloco in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(bloco.size):
            r = roteiro[bloco.a + k]
            r["ini"], r["fim"] = ouvidas[bloco.b + k][1], ouvidas[bloco.b + k][2]

    # palavras sem par (números por extenso, nomes): interpola entre vizinhas
    total = duracao(audio)
    n = len(roteiro)
    i = 0
    while i < n:
        if roteiro[i]["ini"] is not None:
            i += 1
            continue
        j = i
        while j < n and roteiro[j]["ini"] is None:
            j += 1
        t0 = roteiro[i - 1]["fim"] if i > 0 else 0.0
        t1 = roteiro[j]["ini"] if j < n else total
        passo = (t1 - t0) / (j - i)
        for k in range(i, j):
            roteiro[k]["ini"] = t0 + passo * (k - i)
            roteiro[k]["fim"] = t0 + passo * (k - i + 1)
        i = j
    return roteiro


# ---------------------------------------------------------------- legendas

def _ass_tempo(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def legendas_ass(palavras: list[dict], destino: Path, max_palavras: int = 3) -> None:
    """Legenda em blocos curtos; a palavra falada fica amarela."""
    blocos, atual = [], []
    for p in palavras:
        atual.append(p)
        fecha = re.search(r"[.,!?;:…—]$", p["palavra"]) or p["palavra"] in ("—", "-")
        if len(atual) >= max_palavras or fecha:
            blocos.append(atual)
            atual = []
    if atual:
        blocos.append(atual)

    def limpa(s: str) -> str:
        s = s.upper().strip()
        return s if s in ("—", "-") else s.strip(",;:—")

    linhas = []
    for bi, bloco in enumerate(blocos):
        fim_bloco = bloco[-1]["fim"] + 0.15
        if bi + 1 < len(blocos):
            fim_bloco = min(fim_bloco + 0.25, blocos[bi + 1][0]["ini"])
        for k, p in enumerate(bloco):
            ini = p["ini"]
            fim = bloco[k + 1]["ini"] if k + 1 < len(bloco) else fim_bloco
            partes = []
            for kk, q in enumerate(bloco):
                txt = limpa(q["palavra"])
                partes.append(r"{\c&H00D7FF&}" + txt + r"{\c&HFFFFFF&}" if kk == k else txt)
            pop = r"{\fscx112\fscy112\t(0,90,\fscx100\fscy100)}" if k == 0 else ""
            linhas.append(
                f"Dialogue: 0,{_ass_tempo(ini)},{_ass_tempo(fim)},Leg,,0,0,0,,{pop}{' '.join(partes)}"
            )

    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,Anton,112,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,7,3,2,90,90,560,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    destino.write_text(cab + "\n".join(linhas) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ imagem

def _suave(x: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, x)))


def preparar(arq: Path, modo: str, graduar: dict) -> Image.Image:
    """Tela base em 9:16 (ou maior), já com o tratamento de cor do canal."""
    im = Image.open(arq).convert("RGB")
    im = ImageEnhance.Color(im).enhance(graduar.get("saturacao", 0.85))
    im = ImageEnhance.Contrast(im).enhance(graduar.get("contraste", 1.08))
    if graduar.get("quente", True):
        r, g, b = im.split()
        r = r.point(lambda v: min(255, int(v * 1.04)))
        b = b.point(lambda v: int(v * 0.93))
        im = Image.merge("RGB", (r, g, b))
    if modo == "cobrir":
        return im
    # "conter": imagem inteira sobre fundo desfocado e escurecido
    esc = 2
    fundo = im.copy()
    fw, fh = W * esc, H * esc
    s = max(fw / fundo.width, fh / fundo.height)
    fundo = fundo.resize((int(fundo.width * s) + 1, int(fundo.height * s) + 1), Image.LANCZOS)
    fundo = fundo.crop(((fundo.width - fw) // 2, (fundo.height - fh) // 2,
                        (fundo.width - fw) // 2 + fw, (fundo.height - fh) // 2 + fh))
    fundo = fundo.filter(ImageFilter.GaussianBlur(60))
    fundo = ImageEnhance.Brightness(fundo).enhance(0.45)
    s = min(fw * 0.94 / im.width, fh * 0.62 / im.height)
    frente = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    fundo.paste(frente, ((fw - frente.width) // 2, int(fh * 0.40 - frente.height / 2)))
    return fundo


def quadros_da_cena(tela: Image.Image, cena: dict, n: int):
    """Gera n quadros com zoom/movimento lento (Ken Burns) suavizado."""
    tw, th = tela.size
    base_w = min(tw, th * W / H)
    base_h = base_w * H / W
    z0, z1 = cena.get("zoom", [1.0, 1.12])
    (cx0, cy0), (cx1, cy1) = cena.get("de", [0.5, 0.5]), cena.get("para", cena.get("de", [0.5, 0.5]))
    for f in range(n):
        t = _suave(f / max(1, n - 1))
        z = z0 + (z1 - z0) * t
        cw, ch = base_w / z, base_h / z
        cx = (cx0 + (cx1 - cx0) * t) * tw
        cy = (cy0 + (cy1 - cy0) * t) * th
        x0 = min(max(cx - cw / 2, 0), tw - cw)
        y0 = min(max(cy - ch / 2, 0), th - ch)
        s = cw / W
        yield tela.transform((W, H), Image.AFFINE, (s, 0, x0, 0, s, y0), resample=Image.BICUBIC)


# ------------------------------------------------------------------- main

def montar(spec_arq: Path, idioma: str, audio_externo: Path | None, saida: Path | None) -> Path:
    spec = json.loads(spec_arq.read_text(encoding="utf-8"))
    versao = spec["versoes"][idioma]
    cenas = versao["cenas"]
    fps = spec.get("fps", 30)
    pasta_img = (spec_arq.parent / spec["pasta_imagens"]).resolve()
    saida = saida or (spec_arq.parent / spec["pasta_saida"] / f"{spec['id']}_{idioma}.mp4").resolve()
    saida.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        if audio_externo:
            bruto = audio_externo
        else:
            voz = Path(versao["voz_piper"]).expanduser()
            print(f"[narração] Piper: {voz.name}")
            bruto = narrar_piper(cenas, voz, tmp, versao.get("velocidade", 1.05))

        print("[alinhamento] Whisper…")
        palavras = alinhar(cenas, bruto, idioma, spec.get("whisper", "small"))
        ass = tmp / "leg.ass"
        legendas_ass(palavras, ass)

        fala_fim = palavras[-1]["fim"]
        total = fala_fim + SEGURA_FINAL
        inicios = []
        for i in range(len(cenas)):
            ini = min(p["ini"] for p in palavras if p["cena"] == i)
            inicios.append(0.0 if i == 0 else ini - 0.08)  # corte um tiquinho antes da fala

        # áudio: limpeza + volume padrão do YouTube (-14 LUFS)
        audio = tmp / "audio.wav"
        filtro_a = (
            "highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,"
            f"apad=pad_dur={SEGURA_FINAL + 0.5},loudnorm=I=-14:TP=-1.5:LRA=9"
        )
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(bruto), "-af", filtro_a,
                        "-ar", "48000", "-ac", "2", "-t", f"{total:.3f}", str(audio)], check=True)

        vf = (
            f"subtitles={ass}:fontsdir={FONTES},"
            "vignette=PI/5,noise=alls=5:allf=t,format=yuv420p"
        )
        cmd = ["ffmpeg", "-v", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
               "-i", str(audio), "-vf", vf,
               "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high",
               "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(saida)]
        enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

        cache: dict[tuple, Image.Image] = {}
        quadro_total = int(round(total * fps))
        feitos = 0
        for i, c in enumerate(cenas):
            fim = inicios[i + 1] if i + 1 < len(cenas) else total
            n = int(round(fim * fps)) - int(round(inicios[i] * fps))
            if i + 1 == len(cenas):
                n = quadro_total - feitos
            chave = (c["imagem"], c.get("modo", "cobrir"))
            if chave not in cache:
                cache[chave] = preparar(pasta_img / spec["imagens"][c["imagem"]]["arquivo"],
                                        chave[1], spec.get("cor", {}))
            for q in quadros_da_cena(cache[chave], c, n):
                enc.stdin.write(q.tobytes())
            feitos += n
            print(f"[vídeo] cena {i + 1}/{len(cenas)} ({n / fps:.1f}s)")
        enc.stdin.close()
        if enc.wait() != 0:
            raise SystemExit("ffmpeg falhou")

    print(f"[pronto] {saida} ({total:.1f}s)")
    return saida


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path)
    ap.add_argument("idioma", choices=["en", "pt"])
    ap.add_argument("--audio", type=Path, help="narração pronta (ElevenLabs etc.) em vez do Piper")
    ap.add_argument("--saida", type=Path)
    a = ap.parse_args(argv)
    montar(a.spec, a.idioma, a.audio, a.saida)


if __name__ == "__main__":
    sys.exit(main())
