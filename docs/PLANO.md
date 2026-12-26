# Plano do projeto Auto Translation Core

Versão 2, de 25/12/2026. Segue o [DESIGN.md](DESIGN.md) e o [ROTEIRO-ONDAS.md](ROTEIRO-ONDAS.md). Nenhuma etapa publica nada no Nexus sem o ok do autor, e a publicação passa pela sessão "Nexus (Texto e Arte)".

## Numeração

Este plano usa só as etapas abaixo. As fases F0 a F5 do DESIGN.md e as ondas 0 a 3 do ROTEIRO-ONDAS.md valem como nomes antigos:

| Etapa aqui | Fase no DESIGN | Onda no ROTEIRO |
| --- | --- | --- |
| 0 | F0 | (antes da onda 0) |
| 1 | F1 | Onda 0 |
| 2 | F2 (F3 fica dentro dela) | Onda 1 |
| 3 | (sem fase; publicação das línguas novas) | Onda 2 |
| 4 | F4 | Onda 3 |
| 5 | F5 | (sem onda) |

## Quem faz o quê

- Esta sessão cuida do repositório `AutoTranslationCore`: documentos, plano, coordenação, revisão.
- Cada sessão de mod (MCM, PAT, SMAT, DAT) cuida do código e da página do próprio mod. Não copia código do núcleo para dentro do mod. Usa a DLL do núcleo quando ela existir.
- Código do núcleo: a sessão do MCM faz a extração do motor (Etapa 1), a pedido do autor. Esta sessão revisa.
- Publicação no Nexus: sempre pela sessão "Nexus (Texto e Arte)", depois do ok do autor.

## Decisões tomadas

| Decisão | Resposta do autor |
| --- | --- |
| Nome do projeto | Auto Translation Core |
| Política de fontes das línguas novas | Ler as 19 línguas de origem ("melhor fazer logo") |
| Primeiras línguas novas | Árabe, urdu, marathi, chinês tradicional |
| Primeiro mod a começar | MCM Auto Translator ("ele é mais popular") |
| Escolha de origens (FOMOD) | Fica no núcleo, não no MCM. Todo pacote continua lendo todas as línguas; o usuário escolhe quais origens instalar |
| Cache de modelos por par | Sim, dentro do núcleo, só para as línguas novas. Os publicados não mudam agora |
| Lista de teste | Não existe mais perfil Default. Golden set atual vale como referência |
| Transição | Por ondas. Pacotes publicados ficam no ar até cada língua ser migrada |
| Polonês | Só destino, em todos os mods. PAT 1.2.0 com polonês já publicado |
| Perfil de teste no jogo | MmXJHs_Hg |
| Aviso quando a origem detectada está desmarcada | Sim (decidido pelo projeto: aviso curto na tela, detalhe no log) |
| Origens iguais para MAT, PAT, SMAT e DAT | Sim (decidido pelo projeto: um conjunto só, vem do núcleo) |
| Núcleo para as línguas novas ainda não publicadas | Obrigatório |
| Núcleo para as 11 línguas já publicadas | Não necessário. Os pacotes atuais continuam com o motor próprio até a migração (Etapa 4) |
| DAT | Entra no núcleo, mas por último (Etapa 4), com backend de helper |
| Repositório público | Sim |
| Licença do código do núcleo | MPL 2.0, arquivo `LICENSE` (decidido pelo projeto, 25/12; mesma licença do motor Bergamot) |
| Islandês | Entra na Etapa 4, depois do vietnamita. O registro de 25/12 diz Release, base-memory nos dois sentidos (en-is, is-en). Teste de qualidade antes de publicar (decidido pelo projeto, 25/12) |
| DAT no Vortex | Não mexer no perfil de teste nem em `Data\SKSE\Plugins` agora. A DLL do DAT que sobrou ali é implantação do Vortex; o autor decide a limpeza pela interface (decidido pelo projeto, 25/12) |
| Trava do motor (`apiMutex`) | Opção (b): lotes pequenos nos mods, tamanho medido na Etapa 2. Motor não muda agora (decidido pelo projeto, 25/12) |

## Decisões pendentes

Cada etapa abaixo diz qual delas espera.

Nenhuma pendência de decisão. O islandês foi decidido em 25/12 (tabela de decisões).

## Etapas

### Etapa 0: medição (nenhum mod muda)

Objetivo: confirmar o desenho antes de escrever código de produção. Já parte feita pela sessão do MCM (ver [RESULTADOS-ONDA0.md](RESULTADOS-ONDA0.md)).

Feito:
- Golden set de 42 textos em inglês, saída PT-BR do motor, com hashes (`golden/`, em `RESULTADOS-ONDA0.md`).
- Teste de carga, no mesmo processo: a DLL é compartilhada (mesmo handle, contagem de referência), mas cada `mcmat_load` cria um modelo novo. O segundo modelo `en-pt` custou +329 MB de memória privada. Ver `tools/test_load.py`.
- Teste de carga, em dois processos: a memória dos modelos é duplicada.

Falta:
- Ler o `Store.cpp` inteiro e confirmar se traduções do cache são refeitas quando `-rN` muda.
- Montar o golden do MCM com o pipeline completo (o golden atual é só o motor).
- Definir o identificador de regras do núcleo. A troca do `-r8` do MCM (em `native/src/Worker.cpp`) fica para a Etapa 2 ou para a API que trouxer as regras.

Consequência já decidida: o núcleo precisa de cache de modelos por par dentro do processo. Sem isso, cada mod paga o modelo de novo.

### Etapa 1 (Onda 0): núcleo v1

Objetivo: o núcleo traduz as quatro línguas novas, sem mexer em mod publicado.

Sem pendências de decisão: a API é fixada nesta etapa.

Feito:
- DLL com motor e cache (API v1), 40 checagens; golden en-pt em 42 de 42.
- Pares `ar`, `ur`, `mr`, `zh_hant` nos dois sentidos (item 3).

Feito em 25/12 (item 4 e 5):
- Pares `X-en` das 18 origens da v1 (9 do MCM, 4 da fase de língua nova, 5 novas), com golden e regressão (`tools/teste_origens_novas.py`).
- FOMOD de origens (item 5): quatro zips em `releases/` (ar, ur, mr, zh_hant), testados por `tools/teste_pacote_nucleo.py` e `tools/simula_fomod.py`.

Falta:
- Revisão da qualidade das saídas das línguas novas (item 6). Golden de regressão feito (`tools/teste_golden_novas.py`).
- Teste de carga e de memória com a DLL final: medido (`docs/TESTES.md`, cerca de 330 MiB por par). Falta a medida no jogo, com o consumidor.
- Testes de exibição e no jogo (itens 7 e 8).

O teste de compatibilidade do item 6 está coberto pelo golden en-pt (42 de 42).

1. Extrair o motor do MCM para `native/`, como `TranslationCore.dll`. Ponto de partida: `translator/src/mcmat_translator.h` (API C já separada, sem SKSE e sem thread própria). A v1 tem só motor e cache: `Version`, `GetModel`, `ReleaseModel`, `Translate`, `Free`, `LoadedCount` e `Loaded`. Roteamento e store (`Route`, `Detect`, `Lookup`, `Queue`, e `Pipeline.cpp`, `Text.cpp`, `Store.cpp` do MCM) ficam para uma versão seguinte da API (DESIGN.md, seção 3). Decidir antes da Etapa 2 se algum mod precisa deles.
2. Cache de modelos por par, com um handle por `GetModel` (campos `GetModel` e `ReleaseModel` da tabela de `TC_GetApi(1)`).
3. Pares `ar`, `ur`, `mr`, `zh_hant`, nos dois sentidos, com o modelo `base-memory`. Manifesto por par (nome, tamanho, SHA-256 dos arquivos do modelo, licença).
4. Pares da origem `X-en` para cada língua de origem que o FOMOD oferece. Para ler vietnamita, bengali, hindi, indonésio ou turco, os pares precisam estar na v1 e passar no teste. Se não estiverem, essas origens não aparecem no FOMOD da v1. O islandês fica fora do FOMOD da v1 e entra na Etapa 4 (decidido em 25/12).
5. FOMOD de origens no pacote do núcleo: as origens da v1, todas marcadas, inglês travado (ver `docs/ANALISE-FOMOD-ORIGENS.md`).
6. Testes: golden set para cada língua nova (feito como regressão); teste de compatibilidade (mesma fila, mesma saída); teste de carga com a DLL final (feito, ver `docs/TESTES.md`).
7. Teste de exibição no jogo, antes da Etapa 3: árabe e urdu (escrita da direita para a esquerda, letras ligadas), marathi (letras combinadas) e chinês tradicional (fonte). Feito em livro de teste em 25/12 (`docs/TESTES.md`); o teste com o consumidor fica para a Etapa 2.
8. Testes no jogo só depois dos testes de programa, no perfil MmXJHs_Hg, nunca no perfil Default (que não existe mais).



### Etapa 2 (Onda 1): mods leves, começando pelo MCM

Objetivo: os mods leem o núcleo e viram arquivos pequenos para qualquer idioma.

1. MCM primeiro: troca a própria DLL pela do núcleo. Saída igual ao golden set do MCM, com o pipeline completo.
2. Depois SMAT e PAT.
3. DAT não entra nesta etapa (fica com o motor próprio até a Etapa 4).
4. Pacotes antigos (11 por mod) não mudam nesta etapa. O PAT tem 11 zips (`upload-pl`, com polonês), conferido em `releases/1.2.0`; a quantidade de arquivos na página do Nexus não foi conferida; o polonês está publicado (ROTEIRO-ONDAS.md, seção 1).
5. Em cada mod, tira o Engine próprio. Detecção e roteamento só saem quando a API tiver `Route` e `Detect`; as regras de `Text` ficam no mod.



Revisão: cada mod tem a própria rodada de revisão, feita na sessão do mod.

### Etapa 3 (Onda 2): primeiras línguas novas publicadas

Objetivo: publicar árabe, urdu, marathi e chinês tradicional.

1. Por língua: um zip do núcleo e os mods leves.
2. Na página de cada mod, a versão leve aparece como "precisa do núcleo do seu idioma". O pacote antigo continua disponível.
3. Publicação pela sessão Nexus, com ok do autor.

A licença do código do núcleo já está decidida (MPL 2.0, arquivo LICENSE). Não bloqueia mais o zip.

Antes de publicar o zh_hant, revisar as traduções de chinês tradicional (RESULTADOS-ETAPA1.md, seção 4).

### Etapa 4 (Onda 3): línguas em desenvolvimento restantes e migração

Sequência, uma língua de cada vez:
1. Vietnamita (en-vi `base-memory`, vi-en `tiny`) e islandês (decidido em 25/12; teste de qualidade antes de publicar).
2. Bengali, hindi, indonésio e turco (todos `tiny`). Antes de publicar, teste de qualidade de tradução.
3. Migração das línguas já publicadas, uma de cada vez: núcleo, mod leve, testes, publicação. O pacote antigo fica disponível durante a migração.

O islandês não espera mais nada (decidido em 25/12). O DAT entra aqui, com backend de helper.

### Etapa 5: página do núcleo, completa

O item próprio do núcleo é criado até a Etapa 3, porque as línguas novas dependem dele. Aqui entram os zips das línguas migradas na Etapa 4, com todos os idiomas na página.

## Como cada etapa é revisada

Regra do autor, em `revisar-apos-cada-etapa`:

1. Rodadas em série. Cada rodada relê o código já corrigido. Para só quando uma rodada inteira não acha nada. Não há número máximo.
2. Certo quer dizer certo para o motor. Conferir no comportamento do Skyrim e da biblioteca de tradução. Ver o save, o perfil grande (~800 plugins) e os mods opcionais ausentes.
3. Prever problemas paralelos. Chamadas de dois mods ao mesmo tempo, carga no meio de uma tradução, desinstalar, trocar de versão.
4. Comparar com outros mods. Ler como eles fazem, quando servir.
5. Revisão independente. As rodadas de revisão rodam em subagente com modelo Opus, sem a conclusão de quem escreveu.
6. Etapa final: erros possíveis no teste. Para cada teste, listar o que pode dar errado e por quê. Revisar esses pontos de novo, seguindo o caminho real do código, e corrigir o que for erro.
7. Resposta: cada rodada descrita (o que foi achado e corrigido). A última diz que não achou nada.

Para o código do núcleo, a revisão também confere: thread do jogo ou thread própria, ponteiros nulos, carga única da DLL, versões diferentes da DLL no mesmo processo.

## Riscos conhecidos

- Memória: os modelos não são compartilhados entre `LoadLibrary` do mesmo caminho. O ganho vem do cache por par dentro do núcleo (Etapa 1).
- Modelos `tiny`: bengali, hindi, indonésio e turco têm qualidade menor. Precisam de teste de tradução antes de publicar.
- Islandês: decidido em 25/12 (tabela de decisões). O build do Firefox não foi conferido daqui; o teste de qualidade cobre isso antes de publicar.
- Escrita no jogo: testada em livro de teste em 25/12 (árabe, urdu, marathi e chinês tradicional, sem caixas), não com um mod consumidor. Falta o teste com o MCM usando o núcleo (nível 9).
- Pacote maior para a primeira língua nova: ler as 19 origens faz o núcleo pesar cerca de 510 MB para baixar (estimativa; os 9 pares X-en já medidos somam 386,4 MB descompactados sem lex.bin, ver ROTEIRO-ONDAS.md). É a escolha do autor, mas precisa aparecer na página.
- Tamanho para quem já tem PT-BR: migrar PT-BR para ler as 10 línguas novas sobe o pacote de 281 para cerca de 470 a 490 MB (estimativa, ROTEIRO-ONDAS.md). A economia só aparece com dois ou mais mods instalados.
