# Motor de tradução compartilhado (ideia)

Origem: xCaptainNick, comentário no SMAT (Nexus 204301), 21/12/2026: baixar um "core" de idioma uma vez só e cada mod de tradução usar esse mesmo core para a sua parte.

Esclarecimento do autor (21/12/2026): "essa ideia tem haver com cada mod individualmente dividir o mesmo motor". Não é a coleção do Nexus (Auto Translation Pack, ../AutoTranslationPack/IDEIA.md), que só baixa vários mods de uma vez.

## A ideia

- Um pacote "core" por idioma com o motor de tradução (tradutor Bergamot + modelos) e o que for comum (glossário, correções, cache).
- MAT, PAT, SMAT e DAT continuam mods separados, cada um traduzindo a sua parte (menus MCM, plugins, menus SKSE, diálogos), mas todos usam o mesmo motor instalado uma vez.
- Ganho: hoje cada pacote traz o próprio tradutor e os próprios modelos (pacotes do PAT com 300+ MB cada); com o core, o jogador baixa os modelos uma vez.

## A estudar (sem promessa)

- Onde o core fica e como cada mod acha ele (pasta fixa em Data\SKSE\Plugins?).
- Versões: um mod novo com um core velho, e vice-versa.
- Os mods hoje funcionam sozinhos; o core vira requisito (ou cada mod usa o core se houver e o próprio motor se não houver).
- Cada mod carrega os modelos na memória: com o core, carregar uma vez para todos?

Estado: só ideia, guardada. Resposta ao jogador: boa ideia, guardada, sem promessa.

## Dependência (pergunta do autor, 21/12)

Autor: "se o motor for compartilhado, eles vão acabar ficando depentendes um do outro?"
- Os mods não dependeriam uns dos outros; dependeriam do núcleo (como hoje dependem de SKSE/Address Library).
- Proposta para não criar dependência: núcleo **opcional**. Cada mod continua com o próprio motor; se achar o
  núcleo instalado, usa ele. Ganho só de memória (modelos carregados uma vez), downloads continuam grandes.
- Para ganhar no download, os mods teriam que sair sem modelos e exigir o núcleo (dependência real; versão do
  núcleo x versão do mod vira problema). Decisão do autor pendente.

- 22/12/2026, segundo pedido da mesma ideia (evan, comentário no SMAT): tirar os arquivos de idioma repetidos ("dictionary file") de cada mod e pôr num mod separado, que os outros usam. Respondido que já está na lista, sem data.

## Estudo da transição (22/12/2026)

Pedido do autor: "me apresente como seria essa transição para os usuários [...] distribuição do arquivos em cada mod [...] mais vantajoso [...] pontos negativos [...] dificuldades de atualizações e vantagens". Só proposta; nada decidido.

Medido nos pacotes PT-BR (MAT 1.6.1, SMAT 0.1.1, PAT 1.2.0, DAT 1.0.0):
- Modelos IDÊNTICOS (CRC) entre os 4 mods. São ~98% do zip (MAT 265 de 268 MB; PAT 308 de 311).
- Zips: 268 + 268 + 312 + 309 = 1.157 MB; no disco 375 + 375 + 446 + 480 = 1.676 MB.
- PAT e DAT levam também pt-en; MAT e SMAT não. O núcleo precisa da união (10 modelos, ~315 MB zip).
- Motor: MAT/PAT mcmat_translator.dll, SMAT smat_translator.dll (mesma base); DAT é outro: dat_translator.exe + libopenblas.dll.
- Os 40 arquivos no Nexus somam ~11,6 GB.

Proposta:
- Página nova (nome provisório "Auto Translation Core"): 1 arquivo por idioma (motor + modelos), 10 arquivos.
- Cada mod vira 1 arquivo leve só (~1 MB), igual para todos os idiomas; lê do núcleo qual é o idioma. 40 arquivos -> 14.
  Precisa: corrections.txt de todos os idiomas no mod; fontes CJK do PAT no núcleo ou num opcional.
- Etapa 1: mods procuram o núcleo e, se não houver, usam os próprios modelos (pacotes completos continuam).
- Etapa 2: arquivo leve vira o principal; completo fica como opcional por um tempo.
- Etapa 3: completo sai.
- Sem núcleo: aviso curto na tela, o mod fica parado, sem travar o jogo.
- Cache: tradução já feita tem que continuar valendo (conferir se a impressão digital do cache muda com o motor).
- Núcleo com número de compatibilidade; só acrescentar funções, nunca mudar as antigas.
- DAT: primeiro dividir só os modelos, manter o .exe; unificar o motor depois.
- Mesma pasta não significa mesma memória: cada mod ainda carrega o seu. Carregar uma vez para todos é etapa posterior.

## Risco de rejeição e alternativa (22/12/2026)

Autor: "alterar isso poderia afetar a confiança ou a credibilidade do mod? [...] Não teria uma outra alternativa para isso?"
- Lidos todos os comentários dos 4 mods (182: MAT 53, PAT 65, DAT 51, SMAT 13): 2 pessoas pediram o núcleo (xCaptainNick e vevan), as duas no SMAT. No MAT, nenhuma.
- Downloads únicos em 22/12: MAT 1.964 (111 endossos), PAT 1.010, DAT 799, SMAT 715.
- Recomendação revista: pacote completo continua PRINCIPAL sem prazo para sair; núcleo + arquivo leve entram como OPCIONAIS. Começar pelo SMAT (quem pediu está lá), depois PAT/DAT; MAT por último e só se os números mostrarem interesse. A etapa 3 (tirar o completo) sai do plano.
- Outra saída estudada: arquivo leve que usa os modelos de qualquer outro tradutor completo instalado, sem página nova. Contra: um mod passa a depender do outro.
- Custo: enquanto os dois formatos existirem, mantém-se os 40 completos + 14. Nada decidido.

**Decisão do autor (22/12/2026): "Deixar como ideia".** Nada a construir; se retomar, partir da recomendação revista acima (núcleo opcional, começando pelo SMAT).

- **Terceiro pedido (23/12/2026, phileaschen, página do MAT):** pergunta se MAT e SMAT usam o mesmo modelo da Mozilla e se dá para não baixar duas vezes, com arquivos menores. Resposta: sim, os dois usam os modelos da Mozilla; a ideia já está na lista, sem data.
