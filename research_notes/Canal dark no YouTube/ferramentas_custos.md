# Canal dark (faceless YouTube): ferramentas, pipeline de produção e custos (2025-2026)

Notas pesquisadas em 2026-12-18. Quase todos os preços vêm de resumos de terceiros que citam a página oficial (a página oficial da ElevenLabs não pôde ser acessada diretamente desta sessão, porque o host foi bloqueado). Preços mudam com frequência, então confirme na página do fornecedor antes de usar. Conversões para BRL marcadas com "~" são inferências minhas (câmbio aproximado de R$5,5/US$, sem IOF de 3,5%), não valores citados.

## 1. Roteiro e pesquisa (ChatGPT, Claude, Gemini; prompts; checagem de fatos)

### Takeaway
Uma assinatura de LLM (~R$100/mês) basta para roteiro. ChatGPT Go e Google AI Plus são opções mais baratas, e os planos grátis servem para começar. A checagem de fatos continua manual e importa para a monetização, porque o YouTube penaliza conteúdo repetitivo ou de baixo valor.

### Cited Findings
- O ChatGPT Plus passou a ser cobrado em reais em outubro de 2025: R$ 99,90/mês, só no plano mensal. Valor confirmado em guia consultado em dez/2026 — [Olhar Digital](https://olhardigital.com.br/2025/10/30/internet-e-redes-sociais/chatgpt-lanca-plano-acessivel-no-brasil-cobra-em-real-e-fica-mais-barato/); [Viniensina](https://viniensina.com.br/quanto-custa-chatgpt-claude-gemini/)
- O ChatGPT Go, plano mais barato lançado no Brasil com o Nubank, existe, mas não encontrei o preço confirmado nos trechos que vi — [O Povo](https://www.opovo.com.br/tecnologia/amp/chatgpt-go-openai-e-nubank-lancam-plano-mais-barato.html); [Canaltech](https://canaltech.com.br/apps/chatgpt-go-ou-plus-entenda-qual-e-o-melhor-plano-de-ia-para-voce/)
- Claude Pro: US$20/mês. Em reais, cerca de R$110/mês no mensal ou R$1.100/ano (16,7% mais barato), segundo uma comparação de out/2026. Outra fonte estima ~R$102 pelo câmbio. As fontes divergem — [TabNews out/2026](https://www.tabnews.com.br/PedroMilagre/quanto-custa-chatgpt-gemini-claude-e-copilot-no-brasil-out-2026-e-o-preco-da-api-por-1m-de-tokens); [Hora de Codar](https://horadecodar.com.br/claude-pro-ou-chatgpt-plus/)
- Pagar em dólar com cartão internacional soma IOF de 3,5% — [TabNews](https://www.tabnews.com.br/PedroMilagre/quanto-custa-chatgpt-gemini-claude-e-copilot-no-brasil-out-2026-e-o-preco-da-api-por-1m-de-tokens)
- Google no Brasil: AI Plus R$24,99/mês, AI Pro R$96,99/mês (com Gemini avançado e Veo; 1º mês grátis), AI Ultra R$1.209,90/mês — [Canaltech](https://canaltech.com.br/google-libera-plano-baratinho-de-ia-no-brasil-com-gemini-mais-inteligente/); [Canaltech Ultra](https://canaltech.com.br/apps/plano-de-ia-do-google-que-custa-r-1-mil-chega-ao-brasil-com-veo-3-e-mais/)
- Há tutoriais brasileiros de 2026 que ensinam canal dark com "prompts e IA" e automação com n8n, que liga LLM, TTS e montagem. A fonte é promocional e afirma custo muito baixo — [Hora de Codar](https://horadecodar.com.br/vale-pena-canal-dark-youtube-n8n-2026/); [VideoHighlight (curso grátis)](https://videohighlight.com/v/Tsvl5to1Xnk)
- Hotmart vende cursos pagos de canal dark ("Canal Dark com IA", "Manual do Canal Dark") — [Hotmart](https://hotmart.com/pt-br/marketplace/produtos/canal-dark-com-ia-curso-completo/D108330301U)

### Inferences
- Fluxo típico de prompt (padrão comum nos tutoriais, sem fonte única): pesquisa de tema/concorrentes no vidIQ ou no YouTube → estrutura (gancho nos primeiros 30s, retenção, CTA) → rascunho pelo LLM → reescrita no tom do canal → checagem das datas, números e nomes em fontes primárias. Diferenciar cada vídeo é a defesa contra a política de "conteúdo inautêntico" (seção 6).
- Para quem já paga Google AI Pro (R$96,99), Gemini e Veo vêm no mesmo plano, e isso pode substituir ChatGPT Plus + uma ferramenta de vídeo IA.

### Gaps
- Preço oficial do ChatGPT Go em BRL não confirmado. Não achei guia de checagem de fatos específico para canais dark.

## 2. Voz e narração (ElevenLabs, outros TTS, PT-BR, voz própria, licença)

### Takeaway
A ElevenLabs é a referência para PT-BR. O plano grátis não permite uso comercial, então o mínimo viável é o Starter de US$6/mês, e a maioria dos canais usa o Creator de US$22/mês. Alternativas grátis: Google Cloud TTS (4M caracteres/mês, configuração técnica), vozes do CapCut, Kokoro (local), ou a própria voz.

### Cited Findings
- Planos ElevenLabs (mensal, out/2026): Free $0 / 10k créditos; Starter $6 / 30k; Creator $22 / 121k; Pro $99 / 600k; Scale $299 / 1,8M; Business $990 / 6M. Anual dá 2 meses grátis (Starter ~$5/mês, Creator ~$18,33/mês). O 1º mês do Creator costuma sair por $11 em promoção. Uma fonte mais antiga (dev.to) traz Pro com 500k e Scale a $330, o que parece desatualizado — [Bigvu](https://bigvu.tv/blog/elevenlabs-pricing-2026-plans-credits-commercial-rights-api-costs/); [eesel](https://eesel.ai/blog/elevenlabs-pricing); [dev.to](https://dev.to/techsifted/elevenlabs-pricing-2026-plans-credits-and-api-costs-explained-1549)
- Clonagem instantânea de voz a partir do Starter. Clonagem profissional a partir do Creator. Créditos não usados acumulam por até 2 meses nos planos pagos. Do Creator para cima, o excedente é cobrado por uso — [eesel](https://eesel.ai/blog/elevenlabs-pricing); [smallest.ai](https://smallest.ai/blog/elevenlabs-pricing-plans-cost-what-you-get-in-2026)
- Licença (central de ajuda oficial): o plano grátis não tem licença comercial e exige atribuição ("elevenlabs.io" ou "11.ai" no título). Conteúdo gerado durante assinatura paga pode ser usado comercialmente. O Eleven Music no plano grátis também proíbe uso comercial — [ElevenLabs Help](https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform); [Eleven Music terms](https://elevenlabs.io/eleven-music-v1-terms)
- Alternativas: Google Cloud TTS tem 4M caracteres grátis/mês e vozes Neural2 PT "bem naturais", mas exige conta GCP e não clona voz. Kokoro TTS é open source, local e sem limite. Play.ht grátis dá 12,5k caracteres/mês com PT. MiniMax Speech 2.8 HD é citado como bom em português — [Acervo Digital](https://acervodigital.net/melhores-ias-gratuitas-para-voz-narracao-e-clonagem-de-voz/); [PicassoIA](https://blog.picassoia.com/pt/best-ai-for-generating-voiceovers-in-2026); [Canaltech IAs grátis de voz](https://canaltech.com.br/inteligencia-artificial/ias-gratuitas-para-criar-voz/)
- A ElevenLabs tem biblioteca de vozes específica para YouTube em PT — [ElevenLabs Voice Library](https://elevenlabs.io/pt/voice-library/youtube)

### Inferences
- Cálculo grosso: 1 crédito ≈ 1 caractere no modelo multilíngue padrão. Um roteiro de 10 min tem ~1.400 palavras, ~8–9k caracteres. Starter (30k) cobre ~3 vídeos de 10 min/mês; Creator (121k), ~13–14 vídeos/mês. Starter fica em ~R$33 e Creator em ~R$121 sem IOF.
- A própria voz custa zero e evita o risco de soar "genérico". Um microfone USB básico é o único gasto (sem preço pesquisado).

### Gaps
- Qualidade do Edge TTS e do Fish Audio em PT-BR não confirmada. Preço oficial do MiniMax não pesquisado. Locutor humano freelancer: não achei valores em BRL.

## 3. Visuais (stock, imagens IA, vídeo IA, animação)

### Takeaway
Custo zero com Pexels e Pixabay. Para volume e variedade, Storyblocks (~$21–42/mês) ou Envato Elements (~$10–17/mês; fontes divergem). Imagens IA: Midjourney a partir de $10, Leonardo com plano grátis e a partir de $12, Ideogram ~$7–20. Vídeo IA: Kling (~$9–33), Runway ($12–35), Veo pelo Google AI Pro (R$96,99).

### Cited Findings
- Pixabay: licença permite uso comercial e monetização sem atribuição. Músicas do Pixabay podem gerar reivindicação de Content ID mesmo com uso legal, e o Pixabay emite certificado de licença para contestar — [Mubert](https://mubert.com/blog/pixabay-music-licence-content-id-claims)
- Storyblocks: Essentials $42/mês no mensal ou $252/ano (~$21/mês). Unlimited All Access $65/mês ou $360/ano — [Storyblocks pricing](https://www.storyblocks.com/pricing); [Toolsurf](https://www.toolsurf.com/storyblocks-pricing-2026-plans-costs-cheapest-alternative-2026-plans-features-best-deals-compared/)
- Envato Elements: as fontes divergem, "a partir de $10,75/mês" contra "$16,50/mês ilimitado". Não confirmei na página oficial — [Toolsurf](https://www.toolsurf.com/envato-elements-pricing-2026-complete-plans-cost-guide-2026-plans-features-best-deals-compared/); [Activepieces](https://www.activepieces.com/blog/envato-elements-pricing-vs-adobe-stock-in-2026)
- Midjourney: $10 (Basic) a $120/mês; Standard $30; modo privado a partir de $60. Não tem plano grátis — [eesel](https://eesel.ai/blog/midjourney-pricing); [dev.to](https://dev.to/techsifted/midjourney-pricing-2026-basic-standard-pro-is-the-10-plan-enough-5gmo)
- Leonardo (ago/2026): Free $0; Essential $12 (8.5k tokens); Premium $30 (25k); Ultimate $60 (60k); até 20% de desconto no anual. Ideogram: Plus $20 (ou $15 no anual, 1.000 créditos), Pro $60 ($42 no anual), Team $30/usuário. Uma fonte cita $7 como entrada — [Costbench](https://www.costbench.com/compare/ideogram-vs-leonardo-ai/); [stackscored](https://www.stackscored.com/pricing/ai-image-gen/)
- Kling (página dos EUA lida em 13/11/2026): Standard $6,99 no 1º mês, depois $8,80/mês; Pro $25,99 e depois $32,56/mês. Anual: Standard $79,20, Pro $293,04. Outra fonte dá Pro ~$37/3000 créditos — [Luma (Kling pricing)](https://lumalabs.ai/news/kling-pricing); [eesel](https://www.eesel.ai/en/blog/kling-ai-pricing)
- Runway: Standard $15/mês ($12 no anual), 625 créditos; Pro $35/mês, 2.250 créditos — [Runway pricing](https://runway.com/pricing?tool=runway); [Costbench](https://www.costbench.com/compare/runway-vs-kling/)
- Veo 3 está disponível no Brasil para assinantes do Google AI Pro (jun/2025). Nos EUA, o AI Pro custa $19,99 com ~1.000 créditos no Flow e o Ultra $249,99 — [Mobile Time](https://www.mobiletime.com.br/noticias/10/06/2025/google-veo-3-brasil/); [WaveSpeed](https://wavespeed.ai/blog/pt/cost-and-billing/google-flow-pricing-2026/); [Eastondev](https://eastondev.com/blog/pt/posts/ai/20251204-veo3-pricing-guide/)
- Planos "ilimitados" de IA costumam significar fila lenta ou "relaxed" ilimitada, não volume ilimitado — [stackscored](https://www.stackscored.com/pricing/ai-image-gen/)

### Inferences
- Vídeo IA custa caro por segundo útil. Na prática, canais dark usam imagens IA com efeito Ken Burns/zoom no editor e reservam clipes de vídeo IA para os ganchos.

### Gaps
- Preço do Sora (OpenAI) não pesquisado. Licença do Pexels não confirmada nesta rodada (amplamente conhecida como livre para uso comercial, mas sem fonte aqui). Ferramentas de animação (ex.: After Effects, Vyond) não pesquisadas.

## 4. Edição e legendas (CapCut, DaVinci, Premiere, InVideo, Pictory, automação)

### Takeaway
CapCut (grátis ou Pro ~R$66/mês no app) e DaVinci Resolve (grátis; Studio $295 pagos uma vez) dominam. InVideo e Pictory automatizam do roteiro ao vídeo por $25–59/mês. Pipelines n8n automatizam tudo, com risco de cair na política de conteúdo inautêntico.

### Cited Findings
- CapCut no Brasil (App Store, 1/11/2026): Standard R$32,90/mês, Pro R$65,90/mês, Standard anual R$234,90. O preço muda por canal (site, App Store, Google Play) e com promoções. Em 2025 os planos foram divididos em Standard e Pro, com o Pro a US$19,99/mês nos EUA — [Bigvu](https://bigvu.tv/blog/pt/capcut-gr-tis-vs-pro-vs-286/); [CapCut Help](https://www.capcut.com/pt-br/help/pricing-change); [Pexo](https://pexo.ai/pt/blog/capcut-pro-pricing-brazil-2290)
- DaVinci Resolve: versão grátis disponível. Studio $295, pagamento único — [Capterra](https://www.capterra.com/p/209733/DaVinci-Resolve/pricing/)
- Pictory: Starter $25 (era $29), $19 no anual; Pro $59 ($35 no anual); Teams $119 — [Pictory plans](https://pictory.ai/plans); [Creatify](https://creatify.ai/blog/pictory-pricing-(2026)-plans-credits-and-what-you-ll-actually-pay)
- InVideo AI: fontes conflitantes. Basic a partir de $9/mês; no Capterra, Max $100/mês e Generative $250/mês — [Luma](https://lumalabs.ai/news/invideo-ai-pricing); [Capterra](https://www.capterra.com/p/180680/InVideo/pricing/)
- Fluxo "tradicional" estimado em 8–12 h por vídeo, com boa parte do tempo gasta movendo arquivos entre programas. Estimativa de fornecedor — [Pixo](https://pixo.video/pt/blog/faceless-youtube-channel-guide)

### Inferences
- Legendas: o CapCut tem legenda automática, e o YouTube gera legendas automáticas. Não pesquisei o preço específico de ferramentas de legenda.

### Gaps
- Preço atual do Adobe Premiere Pro em BRL não pesquisado.

## 5. Thumbnails, títulos e SEO (Canva, Photoshop, vidIQ, TubeBuddy)

### Cited Findings
- Canva Pro no Brasil: ~R$34,90–35/mês ou R$290–329/ano (fontes divergem). Pro+ R$49/pessoa/mês na página oficial. Nos EUA, US$18/mês ou US$180/ano — [Labra](https://labra.com.br/preco-canva-pro-para-marketing/); [GamsGo](https://www.gamsgo.com/pt/blog/canva-pro-gratis); [Canva preços](https://www.canva.com/pt_br/precos/?countryCode=br)
- vidIQ: tem plano grátis; Boost $199/ano (~$16,58/mês); Max $468/ano (~$39/mês). Um levantamento de jun/2025 citou de $99 a $833/ano — [Activepieces](https://www.activepieces.com/blog/vidiq-pricing-2026-free-boost-and-max-plans.md); [Toolradar](https://toolradar.com/tools/vidiq/pricing); [Mediacube](https://mediacube.io/pt/blog/the-best-tools-for-youtubers)
- TubeBuddy: Pro $43,20/ano e Legend $278,28/ano, com 50% de desconto para canais com menos de 1.000 inscritos (1of10). Outra fonte dá Pro $12/mês e Legend $27/mês no anual. O preço é localizado por região — [1of10](https://1of10.com/blog/tubebuddy-pricing-review/); [OutlierKit](https://outlierkit.com/resources/youtube-tool-pricing/)

### Gaps
- Photoshop em BRL não pesquisado.

## 6. Música e licenças; política do YouTube

### Cited Findings
- YouTube Audio Library: grátis. A maioria das faixas dispensa atribuição; as faixas CC BY exigem crédito na descrição. A licença vale só para o YouTube — [YouTube Help](https://support.google.com/youtube/answer/3376882); [vidIQ](https://vidiq.com/blog/post/royalty-free-music-youtube-audio-library/)
- Epidemic Sound Creator: ~$9,99/mês no anual ($119,88/ano), entre $17,99 e $19,99 no mensal (fontes divergem). Cobre 1 canal monetizado por plataforma e não cobre anúncios. Trabalho para clientes exige o plano Pro. Pode cancelar a qualquer momento — [Epidemic Creator plan](https://www.epidemicsound.com/our-plans/creator-plan/); [Paste](https://www.pastemagazine.com/article/royalty-free-music-for-creators); [Activepieces](https://www.activepieces.com/blog/epidemic-sound-pricing-plans-and-costs-2026-guide.md)
- Artlist Music & SFX: $9,99/mês no anual, $14,99 no mensal. Não confirmado na página oficial — [Mubert](https://mubert.com/blog/artlist-vs-epidemic-sound-licence-cost)
- Política do YouTube (15/07/2025): "conteúdo repetitivo" foi renomeado para "conteúdo inautêntico" (produzido em massa ou repetitivo). Usar IA não desmonetiza por si só. Os exemplos do próprio YouTube incluem histórias narradas quase idênticas e slideshows com narração repetida. A reincidência pode tirar o canal do YPP — [Search Engine Journal](https://www.searchenginejournal.com/youtube-targets-mass-produced-content-in-monetization-update/550337/); [Plagiarism Today](https://www.plagiarismtoday.com/2025/07/08/youtube-targets-inauthentic-content/); [Pixo](https://pixo.video/pt/blog/faceless-youtube-channel-guide)

### Gaps
- Não achei o texto oficial atual sobre o rótulo de conteúdo alterado ou sintético. Uma matéria datada de jul/2026 cita mudanças em 16/07, e não consegui conciliar com 15/07/2025.

## 7. Cenários de custo mensal, tempo por vídeo e terceirização

### Takeaway
Zero: R$0 (com tempo alto e voz própria ou TTS grátis). Básico: ~R$130–250/mês. Pro: ~R$700–1.500+/mês em ferramentas, mais terceirização. Editores para canal dark no Workana aparecem por cerca de R$50 a US$50 por vídeo.

### Cited Findings
- Workana: anúncio de canal iniciante oferece R$50 por vídeo (10 vídeos iniciais). Outro anúncio limita a US$50 por vídeo, com voz e música fornecidas e o editor gerando as imagens. Há anúncios que pagam por minuto em vídeos de 10–15 min, sem valor divulgado. Na maioria, roteiro e áudio são entregues pelo contratante — [Workana editor canal dark](https://www.workana.com/job/editor-de-videos-criativo-para-canal-dark-roteiro-e-audio-fornecidos); [Workana vídeo canal dark](https://www.workana.com/job/video-para-canal-dark); [Workana editor+locutor](https://www.workana.com/job/editor-de-video-e-locutor-para-canal-dark-no-youtube-parceria-continua)
- Renda média estimada de editor de vídeo no Brasil: R$3.900/mês (estimativa imprecisa) — [meutudo](https://meutudo.com.br/blog/quanto-ganha-um-editor-de-video-freelancer/)
- Segundo a Pixo, os custos crescem rápido com o volume (voz IA, stock, automação) — [Pixo](https://pixo.video/pt/blog/faceless-youtube-channel-guide)

### Inferences (cenários montados por mim com os preços acima; câmbio ~R$5,5, sem IOF)
- **Zero:** LLM grátis + voz própria ou Google Cloud TTS/Kokoro + Pexels/Pixabay + CapCut grátis ou DaVinci + Canva grátis + YouTube Audio Library + vidIQ grátis = R$0. Tempo ~8–12 h/vídeo.
- **Básico (~R$130–250/mês):** ChatGPT Plus R$99,90 (ou Google AI Plus R$24,99) + ElevenLabs Starter ~R$33 ou Creator ~R$121 + CapCut Standard R$32,90 + Canva grátis. Opcional: Epidemic ~R$55 (anual).
- **Pro (~R$700–1.500+/mês só em ferramentas):** Claude/ChatGPT (~R$100) + Google AI Pro R$96,99 (Veo) + ElevenLabs Creator ~R$121 (ou Pro ~R$545) + Storyblocks ~R$115–230 + Midjourney Standard ~R$165 ou Kling Pro ~R$180 + CapCut Pro R$65,90 + Canva Pro ~R$35 + vidIQ Boost ~R$90 + Epidemic ~R$55–110.
- **Terceirizado:** 8 vídeos/mês × R$50–275 de edição = ~R$400–2.200/mês, mais roteiro e narração.

### Gaps
- Não encontrei preços de roteiristas no Workana nem no 99Freelas, nem valores de Fiverr para "faceless YouTube" (o 99Freelas não apareceu nas buscas). Não achei dado independente de tempo por vídeo com fluxo de IA, só a estimativa de fornecedor de 8–12 h no fluxo tradicional.
