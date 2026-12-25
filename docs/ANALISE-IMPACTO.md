# Motor compartilhado: impacto para o jogador e para as páginas

Análise de 25/12/2026. Complementa o [DESIGN.md](DESIGN.md). Nada foi alterado em nenhum mod. Números corrigidos em 25/12 (ver nota no fim).

Nota (25/12): as perguntas da seção 8 já foram decididas no [PLANO.md](PLANO.md) (tabela de decisões) e no DESIGN.md (seção 10). Onde este arquivo discordar do PLANO.md ou do ROTEIRO-ONDAS.md, vale o PLANO.md.

Todos os números são de zips e arquivos medidos em 25/12/2026, para o idioma português (PT-BR). MB aqui é decimal (1 MB = 1.000.000 bytes). O Nexus mostra MiB (2^20) com o rótulo "MB": o zip PT-BR do PAT em `upload-pl`, com 320.935.064 bytes, aparece como 306,1 MB na página. Para comparar com o Nexus, converta: MB decimal × 0,9537 = MiB mostrado. Os outros idiomas seguem o mesmo padrão, mas não foram medidos. "Baixar" é o tamanho do arquivo do Nexus. "Disco" é o tamanho descompactado.

## 1. Fontes das medidas

| Mod | Arquivo medido (PT-BR) | Baixar | Disco |
| --- | --- | --- | --- |
| MAT 1.7.0 | `MCMAutoTranslator/dist/MCM Auto Translator 1.7.0 - Portugues BR.zip` | 281,4 MB | 393,9 MB |
| SMAT 0.2.0 | `releases/0.2.0/upload/SKSE Menu Auto Translator 0.2.0 - Portugues BR.zip` | 282,1 MB | 394,7 MB |
| PAT 1.2.0 | `releases/1.2.0/upload-pl/Plugin Auto Translator 1.2.0 - Portugues BR.zip` | 320,9 MB | 469,4 MB |
| DAT 1.0.2 | `releases/1.0.2/upload/Dialogue Auto Translator 1.0.2 - Portuguese (Brazil).zip` | 317,6 MB | 503,9 MB |

Observação: a pasta `releases/1.8.1/upload` do MAT tem só o zip polonês. O PT-BR medido é o da 1.7.0. Se a 1.8.1 mudou o PT-BR, os números precisam ser refeitos antes de publicar.

Observação sobre o PAT: confirmado em 25/12 na página ao vivo do Nexus (mod 203849, aba de arquivos). O PT-BR publicado é o de `upload-pl` (24/12). O `upload-nova` (22/12, 326,8 MB decimais) não está mais na página principal; ficou em "Old files" como 311,7 MiB.

Divisão de cada zip (medida):

| Mod | Modelos (baixar / disco) | Resto (baixar / disco) |
| --- | --- | --- |
| MAT | 278,2 / 386,4 MB | 3,2 / 7,5 MB (DLL do motor 6,3 MB descompactada e 2,6 MB no zip; plugin 1,0 MB; fomod com imagem) |
| SMAT | 279,0 / 387,3 MB (inclui `lid.176.ftz`, 0,9 MB) | 3,1 / 7,4 MB (DLL do motor 2,6 MB no zip) |
| PAT | 323,8 / 461,3 MB | 3,0 / 7,1 MB (cópia da DLL do motor, 2,6 MB no zip) |
| DAT | 300,2 / 441,1 MB | 17,4 / 62,8 MB (`dat_translator.exe` 4,1 MB no zip e 10,6 MB descompactado; `libopenblas.dll` 13,0 MB no zip e 51,4 MB descompactado; plugin 0,4 MB) |

Os modelos são quase todo o peso: 94,5% a 99,1% do download de cada zip. No disco, a parte de modelos é 98% no MAT, SMAT e PAT, e 87,5% no DAT (ali pesa o openblas).

## 2. O que é igual entre os mods (verificado por hash)

- `en-pt/model.bin`, `de-en/model.bin` e `fr-en/model.bin` têm o mesmo SHA-256 no MAT, no PAT e no DAT. São os mesmos arquivos do Firefox Translations.
- Os `vocab.src.spm` e `vocab.trg.spm` também batem (mesmo CRC).
- A diferença está nos arquivos auxiliares: o DAT e o PAT trazem `lex.bin`, uma lista de palavras candidatas (no PAT PT-BR, só em 7 dos 10 pares). Descompactado, cada `lex.bin` tem de 3,97 a 4,95 MB nos pares europeus e russos (o en-pt do DAT tem 3,97 MB), e 8,6 a 9,4 MB em ja-en, ko-en e zh-en. O DAT traz também um `.yml` de configuração. O MAT não usa `lex.bin`.
- Na união dos quatro zips de PT-BR, cada arquivo de modelo aparece uma vez (32 arquivos únicos por SHA-256): **469,0 MB descompactados, 327,7 MB compactados**. Hoje os quatro mods somam 1.676,1 MB de modelos descompactados e 1.181,2 MB de modelos para baixar.
- Pares que só um mod usa: `pt-en` (só PAT, 37,8 MB descompactados e 26,0 MB no zip). `pt-en` serve para o PAT ler texto escrito em português. Um jogador que só tem DAT ou MAT não precisa dele.

## 3. Quanto ocupa hoje, e quanto ocuparia com o motor separado

Valores para PT-BR, em MB (decimal). "Core" é um pacote por idioma com os modelos da união (469,0 MB descompactados, 327,7 MB no zip) mais a DLL do motor (6,3 MB descompactada, 2,6 MB no zip). Os mods ficam só com o que não é modelo nem motor. Core com download de 330,3 MB e disco de 475,3 MB.

| Cenário | Hoje: baixar | Hoje: disco | Com core: baixar | Com core: disco |
| --- | --- | --- | --- | --- |
| Só DAT | 317,6 | 503,9 | 347,7 (core 330,3 + DAT 17,4) | 538,1 (core 475,3 + DAT 62,8) |
| Só MAT | 281,4 | 393,9 | 330,9 (core 330,3 + MAT 0,6) | 476,5 (core 475,3 + MAT 1,2) |
| Só SMAT | 282,1 | 394,7 | 330,8 (core + SMAT 0,5) | 476,4 (core + SMAT 1,1) |
| Só PAT | 320,9 | 469,4 | 330,7 (core + PAT 0,4) | 476,1 (core + PAT 0,8) |
| MAT + SMAT | 563,5 | 788,6 | 331,4 | 477,6 |
| DAT + MAT | 599,0 | 897,8 | 348,3 | 539,3 |
| Os quatro | 1.207,9 | 1.760,9 | 349,2 | 541,2 |

Leitura:
- Quem tem um mod só perde. Com o core, o download sobe de 4 MB (PAT) a 50 MB (MAT), e 30 MB no DAT. No disco, sobe de 8 MB (PAT) a 83 MB (MAT), e 34 MB no DAT.
- Quem tem dois ou mais ganha. A partir do segundo mod, cada mod novo custa 0,4 a 0,6 MB para baixar (MAT, SMAT, PAT) e 17,4 MB no DAT, em vez de 280 a 330 MB. Com os quatro, o download cai de 1.207,9 MB para 349,2 MB (−71%) e o disco de 1.760,9 MB para 541,2 MB (−69%).
- Por que o DAT ainda custa mais. Ele mantém o helper marian e o openblas (17,4 MB para baixar, 62,8 MB no disco). Os modelos dele já estariam no núcleo.

Um jeito de não penalizar quem tem um mod só: o core ser dividido por "conjunto de mods instalados". O DAT sozinho precisaria dos seus 9 pares com `lex.bin` (300,2 MB no zip), que é o que ele já baixa hoje. Mas isso exige três pacotes de core por idioma em vez de um, o que complica a página. Ver seção 6.

## 4. O que muda para o jogador

**Quem define a língua?** Hoje cada mod sabe a sua língua de três formas: o MAT, o SMAT e o PAT leem `Language=` no INI do pacote; o DAT tem a língua gravada no código (`TargetLang.h`, uma DLL por idioma). No desenho com core, a língua fica no núcleo, em um INI próprio (`TranslationCore.ini`, `[General] Language=PTBR`). Os mods leem a língua dali. Assim:
- o jogador baixa um core por idioma e um mod só para todos os idiomas;
- se um mod tiver INI com outra língua, ele avisa no log e segue a do núcleo.
- Risco: quem instalar o core de um idioma e um mod de outro idioma (por engano) vai ter tudo no idioma do núcleo. O aviso no log e na tela cobre isso.

**Quanto espaço ocupa só o DAT?** 317,6 MB para baixar, 503,9 MB no disco (medido hoje).

**Quanto ocuparia com o motor e o DAT?** Com um core de PT-BR completo: 347,7 MB para baixar e 538,1 MB no disco (seção 3). Com um core dividido por mod, o DAT sozinho baixa o que já baixa hoje (317,6 MB), mas exige três pacotes por idioma.

**É benéfico para ele?** Com um mod só, não em tamanho. Com dois ou mais, sim, muito.

**O mod fica melhor, mais detalhado, mais leve?**
- Mais leve: só para quem tem vários mods (seção 3).
- Mais detalhado: não, a tradução é a mesma. O núcleo não traz qualidade nova sozinho.
- Melhor em outros pontos: um único cache de modelos. Sem o núcleo, cada mod carrega o seu modelo; com o núcleo, cada par é carregado uma vez por processo e custa cerca de 330 MiB (medido em 25/12, ver RESULTADOS-ETAPA1.md); uma correção de regra de idioma vale para todos os mods de uma vez; um modelo novo é trocado em um lugar só.
- Pior: a saída pode mudar ao trocar o `lex.bin` ou o motor. Por isso, antes de unificar, precisa passar pelo golden set (DESIGN.md, seção 8).

## 5. Páginas e arquivos: o que existe hoje e o que mudaria

### 5.1. Arquivos em cada zip hoje

- MAT (um zip por idioma, 11 no total): `SKSE/Plugins/MCMAutoTranslator.dll`, `SKSE/Plugins/MCMAutoTranslator/mcmat_translator.dll`, `MCMAutoTranslator.ini` (padrão e as variantes em `Options/`), `corrections.txt`, fomod (`ModuleConfig.xml`, `capa.jpg`), `models/` com 9 pares (10 no polonês), licenças. O polonês 1.8.1 leva também `Interface/fontconfig.txt`. O Web UI é um zip separado.
- SMAT (um zip por idioma, 11 no total): DLL do plugin, `smat_translator.dll`, `models/lid.176.ftz` (detecção de polonês), INI, `corrections.txt` (no polonês, `corrections_pl.txt`), `licenses/`. Na 0.2.0 o zip polonês também escreve `Fonts:EnablePolish` no INI do framework do SMAT.
- PAT (um zip por idioma, 11 no total, com o polonês; pasta `upload-pl`, a que está no ar): DLL do plugin, `mcmat_translator.dll` (cópia do MAT), `PluginAutoTranslator.ini`, `models/` com os pares do PAT, `Data\Interface\fontconfig.txt` e a fonte do livro CJK (`fonte-livro-cjk-1.0.0`) nos pacotes chinês, japonês, coreano e russo; o polonês leva só o `fontconfig.txt`; licenças, `LEIA-ME.txt`. No upload-pl, `models/lid.176.ftz` está nos 11 zips. Os arquivos `descricao-arquivo-*.txt` são do Nexus, não do zip.
- DAT (um zip por idioma, 11 no total): `DialogueAutoTranslator.dll`, `dat_translator.exe`, `libopenblas.dll`, `models/` com 9 pares (10 no polonês), `LEIA-ME.txt` (gerado por `build_zips.py`), licenças. Nos pacotes russo, japonês, coreano e chinês, `LEIA-ME-FONTE` e a edição manual do `fontconfig.txt`.

### 5.2. Arquivos com o motor separado (cenário "core + mods")

Core (novo, um zip por idioma, 11 no total):
- `TranslationCore.dll` (o que hoje é `mcmat_translator.dll`);
- `models/<par>/` com os pares do idioma (os da união, seção 2);
- `TranslationCore.ini` (idioma, versão);
- `manifest.json` (nome, tamanho, SHA-256 e licença de cada modelo);
- `licenses/` (MPL 2.0 do Firefox e do bergamot-translator, com o aviso de onde está o código-fonte);
- `LEIA-ME.txt`.

| Mod | Arquivos que continuam | Arquivos que saem | Arquivos novos |
| --- | --- | --- | --- |
| MAT | DLL do plugin, INI, `corrections.txt`, fomod, Web UI (zip separado, como hoje) | `mcmat_translator.dll`, `models/` | nenhum |
| SMAT | DLL do plugin, INI, `corrections.txt`, `licenses/`, `models/lid.176.ftz` (se o detector continuar local) | `smat_translator.dll`, modelos de tradução | nenhum |
| PAT | DLL do plugin, INI, fontes CJK, `fontconfig.txt`, `LEIA-ME.txt`, licenças | `mcmat_translator.dll` (cópia), `models/` | nenhum |
| DAT | DLL do plugin, `licenses/` | `dat_translator.exe`, `libopenblas.dll`, `models/` (somente se o motor for trocado; ver seção 6) | nenhum |

Se o DAT continuar com o helper marian (`dat_translator.exe` e `libopenblas.dll`), a pasta dele fica com 62,8 MB. Os modelos saem para o core, e o helper passa a ler de lá.

### 5.3. Página de cada mod no Nexus

Mudanças em cada página (a lista vale para os quatro):
1. Requisitos: adicionar "TranslationCore (versão mínima X), pacote do seu idioma" logo abaixo de SKSE e Address Library. Hoje a página só lista SKSE, Address Library e SkyUI.
2. Idiomas: trocar "Download the file of the language you play in. Only one." por "Baixe o núcleo do seu idioma e o mod. Não instale mais de um núcleo". Hoje o DAT diz "Install one language only", que deixa de valer.
3. Instalação: o passo "Install one language package only" vira "instale o núcleo do seu idioma e este mod". Duas caixas de instalação, uma por arquivo.
4. Tamanhos: cada página passa a dizer o tamanho do mod e o do núcleo. Hoje a página não informa tamanho.
5. Changelog: a versão em que o mod passou a depender do núcleo entra como mudança grande, com o aviso de que a versão anterior continua funcionando (Etapa 2 do PLANO.md, item 4).
6. Descrição de arquivo: `descricao-arquivo-*.txt` (PAT) e o `LEIA-ME.txt` (DAT) precisam mudar para o novo fluxo. Regra da memória: descrição de arquivo sai no idioma do pacote, e a API não muda isso, então é pelo navegador.
7. Seção "Other mods I made": os quatro mods e o núcleo listados em todas as páginas (regra de 17/12).
8. Quantidade de arquivos no Nexus: hoje cada mod tem um arquivo por idioma: MAT 11 (10 na 1.7.0 e o polonês na 1.8.1), SMAT 11, PAT 11 (pasta upload-pl, a que está no ar), DAT 11, mais o Web UI do MAT. Com o núcleo por idioma e mods sem idioma: 11 do núcleo mais 4 mods = 15. Esse é o ganho mais visível na página, mas só se o mod deixar de ser um arquivo por idioma (ver seção 6, opção 2).

## 6. Possibilidades de desenho

Cada opção tem custo para quem baixa e para quem mantém.

**Opção A: núcleo obrigatório, um zip por idioma, mods sem idioma.**
- Jogador: baixa 1 núcleo + os mods que quer. Mais simples.
- Download: de 330,7 a 347,7 MB com um mod (+10 a +50 MB em relação a hoje), 349,2 MB com os quatro.
- Página: 15 arquivos no total.
- Risco: os mods dependem do núcleo; atualização obriga a acompanhar a versão.

**Opção B: núcleo opcional (IDEIA.md, etapa 1).**
- Cada mod mantém o próprio motor e aceita o núcleo se ele estiver instalado.
- Jogador que não quer núcleo não muda nada.
- Custo: mantém o motor duplicado para sempre, e os ganhos só aparecem para quem instala o núcleo. Mais código para o caso "núcleo presente e motor próprio".

**Opção C: núcleo de modelos, sem motor.** Cada mod mantém seu motor (2,6 MB comprimidos no MAT, SMAT e PAT; 17 MB comprimidos no DAT) e só os modelos vão para o núcleo.
- Mais simples de implementar, sem mudar o motor.
- Ganho: o mesmo que a opção A, porque o peso está nos modelos (94,5% a 99% do download).
- Mantém a diferença de saída entre os motores.

**Opção D: pacote único por idioma com os quatro mods dentro (um zip).**
- O jogador baixa um arquivo e o gerenciador de mods vê os quatro mods separados.
- Modelos guardados uma vez, como na opção A, sem depender de versões entre páginas.
- Risco: um zip grande (~349 MB para PT-BR), um arquivo só para atualizar. Cada mod perde a própria página de download, o que muda a forma como o Nexus recebe o autor.
- Já existe a ideia de coleção (`AutoTranslationPack/IDEIA.md`): ela baixa vários mods, mas não divide modelos. Esta opção sim divide.

**Opção E: trocar o motor do DAT (marian + openblas) pelo Bergamot dos outros.**
- Economia: 13 MB de openblas e 4 MB do helper no zip do DAT (51 e 11 MB descompactados), por idioma.
- Custo: a qualidade e a saída do DAT mudam, e o DAT depende de `lex.bin`. Precisa de teste de saída (golden set) antes. Não está decidido se o openblas faz falta para velocidade; não medi.

**Opção F: manter cada mod com o próprio zip e só dividir o `models/` por download separado (um arquivo de modelos por idioma, baixado por qualquer mod).**
- Parecido com a A, sem o motor compartilhado. O motor fica duplicado (2,6 MB comprimidos por mod, 17 MB no DAT). Vantagem: não tem dependência de um executável novo.

**Opção G: SMAT e PAT fundem o pipeline, mantendo quatro mods.** Não muda o download, só o código. O DESIGN.md atual não tem essa divisão: F2 são os mods leves que trocam o motor pela DLL, e F3 não é fase separada. Reduz manutenção, mas não o peso.

Minha leitura: a diferença de tamanho só existe para quem tem mais de um mod. Por isso, se o objetivo for peso, a opção D (pacote por idioma com os quatro mods) entrega o maior ganho para quem baixa tudo, sem risco de dependência entre páginas. Se o objetivo for o jogador escolher mods separadamente, a opção A é a que mais se parece com o que existe. A opção B é a mais segura para o jogador que só quer um mod, e a mais cara para manter.

## 7. Riscos e perguntas antes de começar

1. Mudança de saída. Qualquer unificação do motor pode mudar a tradução de quem já tem o mod. Precisa de golden set (DESIGN.md, seção 8).
2. Compartilhamento de memória. Sem o núcleo, cada mod carrega o seu modelo. Com o núcleo, cada par é carregado uma vez por processo (medido em 25/12: cerca de 330 MiB por par, e dois pedidos do mesmo par usam o mesmo modelo). O que não foi testado é o consumo com os mods reais no jogo.
3. Versões cruzadas. Os quatro mods saíram em datas diferentes (MAT 1.8.1 em 24/12, SMAT 0.2.0 em 23/12, PAT 1.2.0 em 22/12, DAT 1.0.2 em 25/12). Um núcleo novo exige um mod novo que aceite a versão.
4. Tamanho de arquivo no Nexus. O núcleo PT-BR de 330 MB (união, com lex.bin) é maior que os 281 MB atuais de um mod. A API já envia em partes acima de 100 MiB (memória do MAT), mas não foi testado com o pacote novo.
5. Os outros idiomas. Os números são de PT-BR. A união muda por idioma (o polonês, por exemplo, só é destino). Antes de decidir, medir os 11 idiomas.
6. Desinstalação. Com o núcleo compartilhado, desinstalar um mod não tira os modelos. Precisa de texto claro na página ("o núcleo continua instalado enquanto houver um mod que o usa").

## 8. Perguntas para o autor

1. Você prefere o núcleo obrigatório (opção A), opcional (B), só de modelos (C), pacote único por idioma (D) ou outra?
2. O DAT continua com o motor marian, ou entra no Bergamot (opção E)? Isso decide se o DAT entra na mesma conta.
3. Para quem tem só um mod, aceitável um download de 4 a 50 MB a mais (30 MB no DAT), em troca de ganhar com dois ou mais?
4. Quer medir os 11 idiomas antes de decidir? Eu meço (são mais de 40 zips de referência, todos já no disco).

## Nota de correção (25/12)

Recalculado com os zips medidos, em MB decimal. Erros da versão anterior: download de "88% a 95%" (o certo é 94,5% a 99% do download; 87,5% só no disco do DAT); "34 a 56 MB" (o certo é 4 a 50 MB, e o PAT sobe só 4 MB); DLL do motor somada sem compressão e contada duas vezes; PAT com 10 zips em um caso e 11 em outro (conferir a pasta que vai ao ar); a união com 1.208 MB comparada a 1.676 MB de modelos (o certo é 1.181 MB de modelos para baixar).
