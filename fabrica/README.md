# Fábrica do canal (versão 1)

A IA faz o trabalho pesado e você aprova em 3 pontos pelo Telegram.

```
/pauta ──► 💡 ideias ──► ✋ você escolhe
                              │
        🔎 pesquisa com fontes (busca na web)
        ✍️ roteiro no formato do canal
        🧐 checagem de fatos + frases genéricas ──► correção automática
                              │
                    ✋ você lê o roteiro ──► ✏️ pede mudanças (volta)
                              │ ✅ aprova
        📦 títulos, thumbnails, descrição, tags
        🖼️ imagens em domínio público (Met, Art Institute of Chicago)
                              │
                    pacote.md ──► você monta o vídeo
```

## Instalação

```bash
pip install -r requirements.txt
cp .env.example .env      # e preencha as chaves
```

No `.env`:

- `ANTHROPIC_API_KEY`: a chave que você já usa.
- `FABRICA_BOT_TOKEN`: crie um **bot novo** no @BotFather só para a fábrica. Não use o token da Maya, porque os dois não podem rodar no mesmo bot.
- `TELEGRAM_OWNER_ID`: o seu ID. Só você consegue usar o bot.
- `CANAL_NOME`: o nome do canal.

## Uso

```bash
python -m fabrica bot
```

No Telegram:

| Comando | O que faz |
|---|---|
| `/pauta` ou `/pauta forgeries` | 5 ideias, com tema opcional |
| botão **🎬 Produzir** | pesquisa, roteiro e checagem (alguns minutos) |
| botão **✏️ Pedir mudanças** | você escreve o que mudar, em português mesmo |
| botão **✅ Aprovar** | gera e envia o `pacote.md` |
| `/status` | lista as produções |
| `/pacote ID` | reenvia um pacote |

Também funciona no terminal: `python -m fabrica pauta`, `produzir N`, `refazer ID "..."`, `aprovar ID`, `status`.

Tudo fica salvo em `fabrica/producao/<id>/`: dossiê, roteiro, estado e pacote. Essa pasta não vai para o Git.

## Onde mexer

- **Identidade do canal:** edite `estilo.py`. Lá ficam o narrador, as séries, a estrutura, as frases proibidas e o estilo das thumbnails. Todos os agentes leem esse arquivo.
- **Comportamento de cada agente:** `estacoes.py`.
- **Formato do pacote final:** `pipeline.py`, função `_pacote_md`.

## Custo

Usa o Claude Opus 5.5 (US$ 4 por milhão de tokens de entrada e US$ 20 por milhão de saída). Um vídeo passa por pesquisa com busca na web, roteiro, duas checagens, uma revisão e a embalagem, e fica na ordem de **US$ 1 a 3**. Cada pedido de mudança soma uma revisão e uma checagem.

## Próximas fases

1. Narração automática (API do ElevenLabs) e download das imagens.
2. Montagem automática (ffmpeg/MoviePy) e upload agendado (YouTube Data API).
3. Leitura de CTR e retenção (YouTube Analytics) alimentando a pauta.
