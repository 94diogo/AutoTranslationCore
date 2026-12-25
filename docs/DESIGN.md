# Motor de tradução compartilhado (TranslationCore): desenho

Rascunho de 25/12/2026. Retoma a ideia de [IDEIA.md](IDEIA.md), que o autor deixou guardada em 22/12 ("Deixar como ideia"). Pedido de 25/12: começar a desenhar. Desde 25/12 a Etapa 1 tem código em `native/` (API v1 e cache de modelos); ver RESULTADOS-ETAPA1.md.

## 1. Estado atual (medido nos fontes)

Três mods (MAT, PAT, SMAT) têm cópias do mesmo motor, e elas já divergiram. O DAT usa outro motor:

| Mod | Motor | Pipeline / Store / Worker | Observação |
| --- | --- | --- | --- |
| MCMAutoTranslator-github | `mcmat_translator.dll` (Bergamot, API C) | referência | modelos em `models/` (882 MB no repo, com lex.bin) |
| PluginAutoTranslator-github | carrega `mcmat_translator.dll` da própria pasta | Engine, Translate, Polish, Text (1164 linhas), Output próprios | a DLL é cópia da do MCM |
| SKSEMenuAutoTranslator | `smat_translator.dll` (mesma base) | Pipeline, Store, Worker, Text, Scan próprios | diff contra o MCM: Pipeline 304 linhas, Store 433, Worker 885 |
| DialogueAutoTranslator-github | `dat_translator.exe` por par + libopenblas | LineTranslator, PostEdit, LanguageGate próprios | motor de outra família (helper por par, pivô em inglês) |

Consequências:
- Cada zip leva a própria cópia dos modelos. Os modelos `xx-en` são idênticos (CRC) entre os mods. Em cada zip, os modelos são de 94,5% a 99% do download (ver ANALISE-IMPACTO.md; a conta foi refeita na revisão).
- Regra de idioma (`Pipeline`) e regra de cache (`Store`) estão duplicadas e já não são iguais. Um bug corrigido num mod não chega aos outros.
- O MCM tem 1.4 a 1.7 de regras de detecção (`LatinLanguage14`, `PickFromEnglish`, `GermanWeight`...). Essa lógica é a parte mais cara de manter e a que mais deve ser igual em todos os mods.

## 2. O que entra no núcleo e o que fica no mod

**Entra no núcleo (compartilhado):**
1. Motor: carregar pares de modelos, traduzir lote, descarregar. Hoje é `mcmat_translator` no MCM e no PAT, `smat_translator` no SMAT.
2. Modelos por par, com manifesto (nome, tamanho, SHA-256, licença, versão).
3. Roteamento de língua (`Pipeline`): decidir a língua de cada texto e a rota (direta ou pelo inglês).
4. Detecção de língua por texto (listas de palavras, sinais de letra, regras de contexto de página). É a parte que o autor mais ajustou; deve ficar num lugar só.
5. Store: cache (`cache_`), chaves (`keys_`), fila pendente (`pending_`) e correções (`corrections_`), com o código da língua no nome.
6. Impressão digital (fingerprint) das regras: um identificador de versão das regras, no núcleo, usado pelo cache.

**Fica no mod (específico do jogo ou da interface):**
- Leitura da fonte: `Scan` (.pex, config.json, arquivos de tradução, JSON e HTML do Web UI).
- Pontos de gancho no jogo: `Hook`, `Screen`, `webui/`, eventos do SMAT e do MCM.
- Textos de aviso, arte, nexus, descrição, instalador FOMOD.
- Regras próprias de texto: por exemplo, o que é nome interno num `.pex` (`Text`) não é igual ao que é texto de menu de skill, e isso continua no mod.

**Fora de escopo nesta fase:** DAT, que entra por último (seção 10, item 3).

## 3. Forma técnica

- Uma DLL, `TranslationCore.dll`, com a API C versionada (`TC_GetApi(TC_API_VERSION_1)` devolve uma tabela de funções). Depois de publicada, a tabela de uma versão não muda; só se acrescenta uma versão nova. A v1 ainda não foi publicada, então pode mudar até a primeira publicação.
- Caminho fixo para todos os mods: `Data\SKSE\Plugins\TranslationCore\TranslationCore.dll`. A seção 5 depende desse caminho.
- Funções da v1 (implementadas): `Version`, `GetModel`, `ReleaseModel`, `Translate`, `Free`, `LoadedCount`, `Loaded` (diagnóstico). Ver `native/include/TranslationCore.h`.
- Rascunho para versões seguintes (não existem na v1): `IsReady`, `Route`, `Detect`, `Lookup`, `Queue`. A descrição abaixo fica como intenção de desenho.
  - `Route(source, target)`: devolve a rota (lista de pares), sem traduzir.
  - `Detect(texts, count, out)`: língua de cada texto.
  - `Translate(texts, count, source, target, context, out)` (v2): traduz um lote com o contexto (mod, página, arquivo). A v1 só recebe o modelo já escolhido pelo chamador.
  - `Lookup(texts, count, target, out)`: só responde do cache, nunca traduz.
  - `Queue(texts, count, origin)`: põe textos na fila do cache para traduzir no menu ou com o jogo pausado.
- Estado: no máximo 3 pares no cache (regra atual do MCM 1.3). O cache só passa de 3 quando todos os pares estão em uso. `GetModel` devolve um handle por chamada, e `ReleaseModel` solta esse handle. Soltar de novo é ignorado e não tira a referência de outro mod. O par sai quando não tem handle nem `Translate` em andamento, e só se o cache passa do limite ou se o motor falhou (sai mesmo abaixo do limite). Entre os que podem sair, sai o que foi usado há mais tempo.
- Trava: o núcleo carrega e descarrega fora da própria trava, mas o motor tem uma trava interna (`apiMutex`) que segura a tradução inteira. Um pedido de carga de outro par espera a tradução que estiver rodando. Medido: 7,7 s de espera com um lote de 600 frases; carga sozinha de um par, 109 ms. Ver RESULTADOS-ETAPA1.md, seção 4. Decisão de 25/12: lotes pequenos nos mods (opção b); o motor não muda agora.
- Sem thread própria no núcleo. O mod chama o núcleo a partir do próprio worker. O núcleo só responde e não decide quando traduzir. Assim o horário (menu principal ou jogo pausado) continua sendo regra de cada mod, que sabe o estado do jogo.

## 4. Pares e modelos

- Pastas: `Data\SKSE\Plugins\TranslationCore\models\<par>\` (ex.: `en-pt`, `pt-en`), com o modelo Bergamot e um `manifest.json` por par.
- Pacote do núcleo: um zip por idioma, com o motor, os modelos daquele idioma e os `xx-en` que ele usa. Obrigatório para as línguas novas, na ordem ar, ur, mr, zh_hant. Os das 11 línguas já publicadas (pt, ru, ja, zh, es, ko, it, de, fr, en, pl) vêm na migração (Etapa 4 do PLANO.md). Polonês é só destino.
- Os mods leem `manifest.json` e não baixam nada. Pacote antigo (sem núcleo): segue com o motor próprio. Mod leve sem o par, ou com núcleo mais antigo que o mínimo: não traduz; aviso curto na tela, detalhe no log.
- Licença: modelos Firefox Translations e bergamot-translator em MPL 2.0. O pacote mantém os avisos e o link do código-fonte (já feito no MAT, `licenses/THIRD-PARTY.txt`).

## 5. Memória do cache

- Dois mods que carregam a DLL do mesmo caminho no mesmo processo recebem o mesmo módulo do Windows (mesmo handle, contagem de referência). Isso vale para o código da DLL.
- Os modelos não são compartilhados por isso. Medido em 25/12 (RESULTADOS-ONDA0.md, seção 2): cada `mcmat_load` do mesmo par cria um modelo novo, +329 MB de memória privada para `en-pt`. Em dois processos, a memória dos modelos é duplicada.
- Consequência: o núcleo tem um cache de modelos por par dentro do processo. Cada `GetModel` devolve um handle novo, e quem pede um par que já está carregado recebe um handle para o mesmo modelo. Esse é o ganho de memória do desenho.
- Risco: se duas versões da DLL estiverem no mesmo processo, a primeira carregada vence. Por isso a versão do núcleo tem que ser checada antes de usar (seção 6).

## 6. Versões e compatibilidade

- Cada mod declara a versão mínima do núcleo que aceita. Se o núcleo instalado for mais antigo, o mod registra no log e não traduz. O pacote antigo, que tem motor próprio, segue como hoje.
- Se o núcleo instalado for mais novo, usa o núcleo. Só funções antigas são chamadas por mods antigos.
- Regras de idioma mudam com frequência (1.3, 1.4 e 1.5 do MCM trocaram a saída de textos). O fingerprint de regras do núcleo entra na chave do cache. Uma mudança de regra invalida só o que depende dela. Hoje o MAT tem um sufixo `-rN` escrito à mão no fingerprint do cache (`Worker.cpp`, agora `-r8`); o núcleo substitui esse número por um identificador de versão das regras.
- Teste de compatibilidade: a mesma fila de textos com o núcleo novo e o antigo tem que sair igual, salvo quando a mudança de regra foi intencional (teste já usado no MCM 1.3 a 1.5).

## 7. Cache

- Chave: texto de origem + par + versão do modelo (SHA-256 do manifesto) + fingerprint de regras.
- Cache por língua de destino, fora da pasta do mod (`Documentos\My Games\...\SKSE\...`), como hoje, para o Vortex não acusar mudança externa.
- Tradução já feita continua valendo quando o núcleo muda de versão, desde que o fingerprint não mude. Esse é o ponto da IDEIA.md "conferir se a impressão digital do cache muda com o motor"; a resposta do desenho é: não muda, se só o motor for atualizado e as regras não.
- Lote: o modelo responde de forma diferente conforme o lote (achado do MCM 1.3, revisão 4). O núcleo guarda o lote por contexto para a saída ser a mesma em todas as instalações.

## 8. Testes antes de qualquer código de produção

1. Golden set: textos reais de MCM, SMAT, PAT e DAT, com a saída esperada em cada língua. O golden atual (42 textos) está em `golden/`: en-pt com referência de teste; en-ar, en-ur, en-mr e en-zh_hant como regressão, com saída gerada pelo motor e não revisada (ver TESTES.md; RESULTADOS-ONDA0.md cobre só en-pt). Não há mais perfil Default para tirar lista.
2. Teste de carga única: feito em 25/12 (RESULTADOS-ONDA0.md, seção 2). No mesmo processo, a DLL é compartilhada, mas cada modelo é carregado de novo (+329 MB). Em dois processos, a memória dos modelos é duplicada. Por isso a seção 5 foi corrigida: o ganho vem de um cache de modelos por par dentro do núcleo.
3. Teste no jogo: depois, no perfil de teste MmXJHs_Hg (o ADuHhj_xM é do PC antigo), nunca no Default.

## 9. Fases propostas

- F0 (sem mexer em nenhum mod): golden set, teste de carga única e fingerprint de regras. Decide se o desenho segue.
- F1: extrair o translator do MCM (já é projeto separado em `translator/`) para `TranslationCore.dll`, com a API C versionada. Nenhum mod publicado muda. Saída igual ao golden set.
- F2: mods leves, nesta ordem: MCM primeiro (decisão de 25/12, seção 10, item 2), depois SMAT e PAT. Cada mod troca o próprio motor pela DLL e tira o Engine próprio. Detecção e roteamento só saem quando a API tiver `Route` e `Detect`. O `Polish` do PAT é detector de polonês (fastText, `lid.176.ftz`), que só bloqueia; não traduz. Fica no mod até a API ter `Detect`. As regras próprias de `Text` ficam no mod. Quem pediu o núcleo está no SMAT (xCaptainNick, comentário de 21/12).
- F3: não é fase separada. A limpeza de detecção e roteamento espera a API ganhar `Route` e `Detect` (versão seguinte; PLANO.md, Etapa 2).
- F4: DAT. Motor de outra família (helper por par). Decidido na seção 10, item 3: o núcleo ganha backend de helper, por último.
- F5: página do núcleo completa, com os zips de todas as línguas. O item próprio do núcleo é criado até a Etapa 3 do PLANO.md, porque as línguas novas dependem dele.

Os pacotes já publicados seguem sem o núcleo, com motor próprio, até a migração (Etapa 4 do PLANO.md). Os mods leves exigem o núcleo; as línguas novas dependem dele (seção 10, item 1).

## 10. Decisões do autor (25/12)

1. Núcleo: obrigatório para as línguas novas ainda não publicadas; não necessário para as 11 já publicadas (que seguem com o motor próprio até a migração).
2. Primeiro mod: MCM (pedido do autor; a recomendação de 22/12 era SMAT).
3. DAT: entra no núcleo, por último (Etapa 4 do PLANO.md), com backend de helper.
4. Página no Nexus: sim, o núcleo ganha item próprio (decidido; detalhes na Etapa 5 do PLANO.md).
5. Fase F0 é só medição e teste, sem mudar mod publicado: de acordo.

Decisões de 25/12 no PLANO.md: islandês entra na Etapa 4; licença do código do núcleo é MPL 2.0. Nenhuma pendência de decisão restou.

## Notas

- Memória do projeto: `motor-traducao-compartilhado` (pasta de memória do Claude Code, fora deste repositório). Atualizar quando as decisões da seção 10 mudarem.
- Este arquivo é rascunho; nenhum mod publicado depende dele.
