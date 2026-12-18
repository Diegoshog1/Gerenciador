"""
Fábrica de vídeos dos canais (inglês e português).

Uso:
  python -m fabrica bot                      # liga o bot do Telegram (recomendado)

  python -m fabrica pauta ["tema"]           # ideias para o canal em inglês
  python -m fabrica pautabr ["tema"]         # ideias exclusivas para o canal brasileiro
  python -m fabrica produzir N               # produz a ideia N da última /pauta (inglês)
  python -m fabrica produzirbr N             # produz a ideia N da última /pautabr (português)
  python -m fabrica refazer ID en|pt "o que mudar"
  python -m fabrica aprovar ID en|pt         # gera o pacote final daquele idioma
  python -m fabrica adaptar ID               # cria a versão em português de um vídeo aprovado em inglês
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

    def mostrar_pauta(ideias, comando):
        for n, i in enumerate(ideias, 1):
            print(f"\n{n}. {i.titulo_provisorio}  [{i.serie}]\n   🎣 {i.gancho}\n   💬 {i.por_que_funciona}")
        print(f"\nPara produzir: python -m fabrica {comando} N")

    def mostrar_roteiro(estado, idioma):
        print(f"\n✅ Roteiro em {pipeline.caminho_roteiro(estado['id'], idioma)}")
        print(f"   Aprovar: python -m fabrica aprovar {estado['id']} {idioma}")

    if cmd == "pauta":
        mostrar_pauta(pipeline.nova_pauta(" ".join(resto), idioma="en"), "produzir")
    elif cmd == "pautabr":
        mostrar_pauta(pipeline.nova_pauta(" ".join(resto), idioma="pt"), "produzirbr")
    elif cmd in ("produzir", "produzirbr"):
        idioma = "pt" if cmd == "produzirbr" else "en"
        ideia = pipeline.pauta_atual(idioma)[int(resto[0]) - 1]
        mostrar_roteiro(pipeline.produzir_roteiro(ideia, idioma=idioma), idioma)
    elif cmd == "adaptar":
        mostrar_roteiro(pipeline.adaptar_para_pt(resto[0]), "pt")
    elif cmd == "refazer":
        vid, idioma = resto[0], resto[1]
        mostrar_roteiro(pipeline.refazer_roteiro(vid, " ".join(resto[2:]), idioma=idioma), idioma)
    elif cmd == "aprovar":
        idioma = resto[1] if len(resto) > 1 else "en"
        print(f"\n📦 Pacote pronto: {pipeline.aprovar(resto[0], idioma=idioma)}")
        if idioma == "en":
            print(f"   Versão em português: python -m fabrica adaptar {resto[0]}")
    elif cmd == "status":
        for e in pipeline.listar():
            print(f"{e['id']}  —  {pipeline.resumo_status(e)}")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
