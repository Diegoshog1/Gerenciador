# Fábrica dos canais (versão 1)

Um canal em inglês e um canal em português. A IA faz o trabalho pesado e você aprova em 3 pontos pelo Telegram.

```
/pauta ──► 💡 ideias ──► ✋ você escolhe
                              │
        🔎 pesquisa com fontes (busca na web)
        ✍️ roteiro no formato do canal
        🧐 checagem de fatos (IA) + anti-junk (código) ──► correção automática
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
- `CANAL_NOME` e `CANAL_NOME_PT`: os nomes dos dois canais.

## Uso

```bash
python -m fabrica bot
```

No Telegram:

| Comando | O que faz |
|---|---|
| `/pauta` ou `/pauta forgeries` | 5 ideias para o canal em inglês, com tema opcional |
| `/pautabr` ou `/pautabr tatuagem no Brasil` | 5 ideias **exclusivas** do canal brasileiro (ligadas ao Brasil), escritas direto em português |
| botão **🎬 Produzir** | pesquisa, roteiro e checagem (alguns minutos) |
| botão **✏️ Pedir mudanças** | você escreve o que mudar, em português mesmo |
| botão **✅ Aprovar** | gera e envia o pacote (`pacote_en.md` ou `pacote_pt.md`) |
| botão **🇧🇷 Gerar versão em português** | aparece depois de aprovar em inglês: adapta o mesmo episódio para o canal brasileiro, aproveitando a pesquisa e as imagens |
| `/status` | lista as produções |
| `/pacote ID en` ou `/pacote ID pt` | reenvia um pacote |

Também funciona no terminal: `python -m fabrica --help` mostra todos os comandos.

Tudo fica salvo em `fabrica/producao/<id>/`: dossiê, roteiro, estado e pacote. Essa pasta não vai para o Git.

## Onde mexer

- **Identidade dos canais:** edite `estilo.py`. Ele tem um guia para cada canal (`GUIA_DO_CANAL` em inglês e `GUIA_DO_CANAL_PT` em português), com o narrador, as séries, a estrutura, as frases proibidas e as regras de adaptação. Todos os agentes leem o guia do idioma do vídeo.
- **Anti-junk:** `antijunk.py` checa por código, sem IA, cada roteiro: frases proibidas, vícios de texto de IA ("não é X, é Y", perguntas empilhadas, "Imagine...", travessões, adjetivos de clima, trios dramáticos) e trechos ou ganchos repetidos de vídeos anteriores do mesmo canal. Os limites ficam no topo do arquivo. A lista de frases proibidas fica em `estilo.py` (`FRASES_PROIBIDAS`). As listas e regras em inglês foram adaptadas do [slop-guard](https://github.com/eric-tramel/slop-guard) e do [ai-slop-detector](https://github.com/FeedHive/ai-slop-detector), ambos MIT (créditos em `LICENSES-terceiros.md`); os padrões que exigem julgamento vão para a checagem feita pelo modelo.
- **Comportamento de cada agente:** `estacoes.py`.
- **Formato do pacote final:** `pipeline.py`, função `_pacote_md`.

## Custo

Usa o Claude Opus 5.5 (US$ 4 por milhão de tokens de entrada e US$ 20 por milhão de saída). Um vídeo passa por pesquisa com busca na web, roteiro, duas checagens, uma revisão e a embalagem, e fica na ordem de **US$ 1 a 3**. Cada pedido de mudança soma uma revisão e uma checagem. A versão em português de um episódio sai mais barata, porque aproveita a pesquisa.

## Próximas fases

1. Narração automática (API do ElevenLabs) e download das imagens.
2. Montagem automática (ffmpeg/MoviePy) e upload agendado (YouTube Data API).
3. Leitura de CTR e retenção (YouTube Analytics) alimentando a pauta.

## Montador de Shorts (`fabrica/shorts/`)

Transforma um roteiro em JSON num vídeo 9:16 pronto: movimento lento nas
imagens, legenda palavra a palavra (fonte Anton), cor do canal, vinheta,
grão e áudio normalizado em -14 LUFS (padrão do YouTube).

Precisa de `ffmpeg` instalado (`brew install ffmpeg` no Mac).

```bash
# 1. baixar as imagens que faltam (Wikimedia Commons, domínio público)
python -m fabrica.shorts.baixar_imagens fabrica/shorts/parede_vazia.json

# 2a. com a narração da ElevenLabs (recomendado)
python -m fabrica.shorts.montar fabrica/shorts/parede_vazia.json en --audio narracao_en.mp3
python -m fabrica.shorts.montar fabrica/shorts/parede_vazia.json pt --audio narracao_pt.mp3

# 2b. rascunho com voz local (Piper), pra conferir ritmo e cortes
python -m fabrica.shorts.montar fabrica/shorts/parede_vazia.json en
```

Com `--audio`, o tempo de cada cena e das legendas sai do próprio áudio
(alinhamento com Whisper), então trocar a voz não exige mexer no JSON. O texto
da legenda vem do roteiro, não da transcrição, pra nomes saírem certos.
O vídeo sai em `fabrica/producao/shorts/`.

Para o rascunho com Piper, baixe as vozes em
`huggingface.co/rhasspy/piper-voices` (`en_US-ryan-high`, `pt_BR-faber-medium`)
para `~/piper-vozes/`.

No JSON, cada cena tem: `texto` (com as tags da ElevenLabs, que o montador
ignora), `imagem`, `modo` (`cobrir` corta pra preencher a tela; `conter` mostra
a imagem inteira sobre fundo desfocado), `zoom` [início, fim], `de`/`para`
(centro do quadro, 0–1) e `pausa` depois da fala.
