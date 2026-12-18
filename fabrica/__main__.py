"""
Fábrica de vídeos do canal.

Uso:
  python -m fabrica bot                  # liga o bot do Telegram (recomendado)
  python -m fabrica pauta ["tema"]       # sugere ideias no terminal
  python -m fabrica produzir N           # produz o roteiro da ideia N da última pauta
  python -m fabrica refazer ID "o que mudar"
  python -m fabrica aprovar ID           # gera o pacote final
  python -m fabrica status
"""

import sys

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help", "ajuda"):
        print(__doc__)
        return

    cmd, resto = args[0], args[1:]

    if cmd == "bot":
        from .bot import main as bot_main
        bot_main()
        return

    from . import pipeline

    if cmd == "pauta":
        for n, i in enumerate(pipeline.nova_pauta(" ".join(resto)), 1):
            print(f"\n{n}. {i.titulo_provisorio}  [{i.serie}]\n   🎣 {i.gancho}\n   💬 {i.por_que_funciona}")
        print("\nPara produzir: python -m fabrica produzir N")
    elif cmd == "produzir":
        ideia = pipeline.pauta_atual()[int(resto[0]) - 1]
        estado = pipeline.produzir_roteiro(ideia)
        print(f"\n✅ Roteiro em fabrica/producao/{estado['id']}/roteiro.md")
        print(f"   Aprovar: python -m fabrica aprovar {estado['id']}")
    elif cmd == "refazer":
        estado = pipeline.refazer_roteiro(resto[0], " ".join(resto[1:]))
        print(f"\n✅ Roteiro atualizado em fabrica/producao/{estado['id']}/roteiro.md")
    elif cmd == "aprovar":
        print(f"\n📦 Pacote pronto: {pipeline.aprovar(resto[0])}")
    elif cmd == "status":
        for e in pipeline.listar():
            print(f"{e['id']}  —  {e['status']}")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
