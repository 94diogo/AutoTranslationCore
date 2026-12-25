# Plano de testes do núcleo

Revisto em 25/12/2026, depois das rodadas de revisão 1 a 16 e da revisão dos testes desta data. Atualiza o item 6 e o item 7 da Etapa 1 do PLANO.md. Os números vêm de execuções desta data.

## Níveis

| Nível | O que prova | Como roda | Estado |
| --- | --- | --- | --- |
| 1. Programa (API e cache) | Handles, limite de 3 pares, LRU, falhas, uso durante tradução, caminhos | `native/build/test_core.exe` com 6 argumentos (RESULTADOS-ETAPA1.md, seção 5) | Feito: 40 de 40, saída 0 |
| 2. Compatibilidade (golden) | Saída do motor igual à referência | `tools/teste_golden_novas.py <tc_translate.exe>` (en-X, 42 linhas, referência gerada pelo motor) e o `test_core` (en-pt, 42 de 42) | Feito para as quatro línguas novas (regressão) e para en-pt. Revisão da qualidade: pendente (nível 7)
| 3. Pares novos, saída | Os quatro pares carregam e produzem saída nos dois sentidos | `tc_translate` com `golden/input_en.txt` (en-X) e a saída em X-en (ida e volta) | Feito: 42 linhas em cada sentido, sem linha vazia; determinismo conferido. Ida e volta medida (ver abaixo)
| 4. Falhas injetadas | Nenhum estado preso quando uma alocação ou o motor falha | Motor falso com `/EHs /EHc-` (rodada 7) | Refeito em 25/12 com o build atual, fora do repositório (não está no `tools/`): a variante com `/EHc-`, como o CMake compila, passa em DIRECT, CATCH e PARTIAL, com recarga depois. As variantes sem `/EHc-` (controle negativo) travam com código 7, que é o defeito da rodada 7 |
| 5. Cobertura de fontes | As fontes cobrem os caracteres das saídas de teste | `python tools/teste_cobertura_fontes.py <saídas> -- <fontes>` | Feito para as 8 frases de smoke e para as 42 linhas do golden (ver abaixo) |
| 6. Memória | Consumo do núcleo por número de pares em uso | Medida fora do repositório, com a DLL final (ver abaixo). Refeita em 25/12 | Feito; 25/12: 1 par 332,1 MiB, 4 pares 1.324,1 MiB |
| 7. Qualidade de tradução | A tradução faz sentido na língua | Textos reais de cada língua e revisão | Pendente |
| 8. Exibição no jogo | Escrita certa e fonte carregada no Skyrim | Livro de teste com DSD e fontlib (receita em memória) | Pendente, precisa do jogo aberto |
| 9. Consumidor no jogo | A DLL carrega no SKSE e responde a um mod | Depende do MCM migrar para o núcleo (Etapa 2) | Pendente |

## Resultados desta data

Cobertura de fontes, com as saídas de `tc_translate` sobre `smoke_en.txt` (8 frases):

- Árabe (23 caracteres distintos): Noto Naskh Arabic cobre tudo. Arial e Segoe UI também.
- Urdu (31): Noto Naskh Arabic cobre tudo. Arial e Segoe UI também.
- Arial não tem nenhum dos 36 caracteres do marathi nem dos 36 do chinês tradicional. Segoe UI também não. Por isso as fontes de cada escrita são as Noto (ou Nirmala e SimSun, como comparação).
- Marathi (36): Noto Sans Devanagari cobre tudo. Nirmala UI também.
- Chinês tradicional (36): Noto Sans CJK TC cobre tudo. SimSun também.

Para as 42 linhas do golden, as três fontes também cobrem tudo: 38 caracteres distintos em árabe, 41 em urdu, 52 em marathi e 170 em chinês tradicional (fontes Noto). Um texto de outro mod pode trazer caracteres que nenhuma destas fontes tem. O corpus maior fica para o nível 7.

Memória (privada, em MiB; medida com a DLL final, carregando os pares e traduzindo uma frase por par):

- 1 par: 340 MiB.
- 2 pares: 668 MiB.
- 3 pares: 999 MiB.
- 4 pares: 1.329 MiB.

Cada par novo custa cerca de 330 MiB (328 a 331). A medida de +329 MiB por par, da Etapa 0 (`tools/test_load.py`, divide por 2^20), é a mesma grandeza. Os pares medidos foram en-pt, ar-en, en-ar e ur-en. Sozinho, en-mr deu 329 MiB e en-zh_hant deu 384 MiB: o modelo de zh_hant tem 43,8 MB, contra 31,6 MB dos outros pares novos.

Essa medida inclui o processo inteiro. A Etapa 0 mediu o mesmo custo com a DLL do MCM, e os valores batem.

Pico do `test_core` completo (pares en-pt, ar-en, en-ar e ur-en): 1.323 MiB de memória privada. Esse teste segura quatro pares ao mesmo tempo nos casos de limite e de concorrência, por isso o pico corresponde a quatro pares.

## Golden e ida e volta das línguas novas

- Saída en-X de `golden/input_en.txt` (42 linhas): `golden/output_en-ar.txt`, `output_en-ur.txt`, `output_en-mr.txt`, `output_en-zh_hant.txt`. Geradas pelo próprio motor, não revisadas. O teste `tools/teste_golden_novas.py` compara e acusa mudança; não diz se a tradução está certa. Hashes em `golden/MANIFESTO-SHA256.txt`.
- O manifesto também tem três linhas de procedência, não de arquivos do repositório: a DLL do motor, o `model.bin` de en-pt e o `mcmat_cli.exe` usados para gerar a referência. Conferido em 25/12: `model.bin` e `mcmat_cli.exe` batem. A DLL `mcmat_translator.dll` do MCM hoje tem outro hash (18BF… contra DE7A… no manifesto); o golden continua igual com o build atual, então a saída não mudou. A causa não foi verificada (recompilação ou outro build). Não é falha de teste.
- O script confere cada referência com o `golden/MANIFESTO-SHA256.txt`: hash que não bate, linha ausente ou manifesto ausente (código 1 ou 2) são falha. Ver `tools/teste_golden_novas.py`.
- Ida e volta (en → X → en), `golden/roundtrip_en-X-en.txt`: a linha volta igual, sem diferença de maiúsculas, em 10 de 42 (árabe), 8 de 42 (urdu), 5 de 42 (marathi) e 2 de 42 (chinês tradicional). Ignorando maiúsculas, os números sobem para 11, 13, 7 e 3. A semelhança média (difflib) é de 0,72 a 0,77 com a caixa original. Esse cálculo foi feito à parte e não está em `tools/`. A ida e volta não mede a qualidade da tradução.
- Marcadores perdidos já na saída en-X (`{}`, `%d`, `\\n` literal, tags). Exemplos conferidos: urdu perdeu `\\nDefault: {}` na linha 32; chinês tradicional trocou `{}` por `{` na linha 28; marathi trocou `%d` por `% d` na linha 13; árabe trocou a cor `#ff000` na linha 14. Pelo `tools/teste_golden_novas.py`, a contagem de linhas com marcador diferente é 3 (ar), 2 (ur), 1 (mr) e 1 (zh_hant). Esses números são aviso e não reprovam o teste. O núcleo v1 não confere marcadores. O `TokensKept` do MCM confere `{}`, `%x` e `$`, mas não confere `\n` nem tags como `<font>`. Um mod que chame o núcleo direto precisa conferir os dois antes de usar a tradução. Isso fica para a Etapa 2.

## Fontes usadas no teste

Os arquivos ficam em `tests-fontes/` (fora do Git, ver `.gitignore`). Baixados de `https://github.com/google/fonts` (pasta `ofl/`) e de `https://github.com/notofonts/noto-cjk` (`Sans/LICENSE`):

- `NotoNaskhArabic.ttf` (versão variável `NotoNaskhArabic[wght].ttf` no Google Fonts; OFL 1.1, texto em `OFL-notonaskharabic.txt`)
- `NotoSansDevanagari.ttf` (versão variável `NotoSansDevanagari[wdth,wght].ttf`; OFL 1.1, texto em `OFL-notosansdevanagari.txt`)
- `NotoSansCJKtc-Regular.otf` (OFL 1.1, texto em `OFL-notosanscjk.txt`)

Fontes do Windows usadas só como comparação, que não podem ir no mod: Arial e Segoe UI (Microsoft, proprietárias); Nirmala UI (Microsoft); SimSun (ZHONGYI Electronic). O `mingliub.ttc` que está em `C:\Windows\Fonts` só tem as faces da extensão B, por isso não cobre os caracteres comuns de chinês tradicional. O MingLiU comum não está instalado neste PC.

Para o mod, o CJK (16 MB) é o principal custo. A subset não pode sair só dos textos de teste, porque a tradução é gerada na hora. Antes de publicar, escolher um conjunto fixo: os caracteres do vocabulário de saída de cada modelo (`vocab.trg.spm`), ou um conjunto de caracteres de uso geral como o Big5. A decisão fica para a Etapa 3.

## O que não está coberto e por quê

- Qualidade das saídas X-en: não há texto de entrada na própria língua para comparar. Só a ida e volta (en → X → en) foi medida, e ela não prova que a tradução está certa.
- Marcadores e tags: o núcleo v1 não confere. Ver os casos acima.
- Qualidade de tradução (nível 7). Não há texto real de urdu, marathi nem chinês tradicional para comparar. A revisão de chinês tradicional ("Dragonborn" saiu "龍之初") está na Etapa 3 do PLANO.md.
- Exibição no jogo (nível 8). As fontes cobrem os caracteres, mas isso não mostra a forma correta da escrita. Não está confirmado se o Scaleform do Skyrim faz a ligação das letras do árabe ou o agrupamento das marcas do devanagari. O nível 8 decide isso. Ele precisa do Skyrim aberto e de uma pessoa acompanhando a tela, por isso não foi feito de forma autônoma.
- Consumidor no jogo (nível 9). Nenhum mod instalado usa `TranslationCore.dll` ainda. O MAT e o PAT instalados usam o próprio motor.
- Entrada que não é UTF-8 (25/12): o núcleo não valida o texto de entrada. Com UTF-16 de verdade, o `tc_translate` perde o texto no primeiro byte nulo (ele passa a linha como `const char*`) e devolve quase nada, com código 0. Quem chama (o mod) precisa ler o arquivo como UTF-8 e tratar o texto antes.
- Par com idioma errado (25/12): `ar-en` recebe o golden em inglês e devolve 38 de 42 linhas idênticas ao original, com pequenas alterações (por exemplo a cor `#ff0000` vira `#ff000`). Sem erro. O núcleo não detecta o idioma; isso é do detector de cada mod.
- Build no repositório do MCM (25/12): o `FetchContent` do PCRE2 tem `SOURCE_DIR` fixo em `translator/extern/pcre2`, e o build regrava `translator/extern/translations/...`. As duas pastas são ignoradas pelo Git, então nenhum arquivo versionado muda, mas o build escreve dentro do repositório do MCM. Correção no lado do MCM (dono: a sessão do MCM), ainda não testada: tirar o `SOURCE_DIR` fixo do `FetchContent_Declare` do PCRE2 e apontar `FETCHCONTENT_SOURCE_DIR_PCRE2` para uma cópia fora do repositório. `FETCHCONTENT_BASE_DIR` não serve, porque o `SOURCE_DIR` explícito o sobrescreve. A pasta do marian também é gerada pelo build e precisa do mesmo tratamento. Não mexido aqui.
- Código de falha do CLI (25/12): `tc_translate` devolve 1 em falha de carga, entrada que não abre, API indisponível e falha de tradução. Pasta inexistente ou caminho inválido também dá 1. A API devolve 2 para arquivo ausente e falha do motor (`TranslationCore.cpp`, linhas 245 e 254), 1 para caminho inválido e 3 para modelo com falha ainda em uso. É esse código que vale para o mod.

## Rodada de 25/12 (bateria completa)

- Build limpo em pasta nova (`cmake` com `env.cmd` do MCM): 248 de 248 passos, sem erro, com avisos de compilador (C4319 e D9025). DLL de 6.308.864 bytes, igual em tamanho à medida antes; o hash difere do build anterior, então o tamanho é a única igualdade confirmada. O build regravou `translator/extern/.../git_revision.h` no MCM. É arquivo ignorado pelo Git; nenhum arquivo versionado mudou.
- `test_core`: 40 de 40 em cinco rodadas seguidas (sem falha intermitente), saída 0.
- Golden das quatro línguas novas: 4 iguais, saída 0. Saída do motor igual nas duas execuções (determinismo).
- Ida e volta: exato 10, 8, 5 e 2; sem caixa 11, 13, 7 e 3. Mesmos números da rodada anterior.
- Cobertura de fontes: Noto cobre as saídas de ar, ur, mr e zh_hant. Arial falha em marathi (faltam 52) e chinês tradicional (faltam 170), como esperado; msyh.ttc cobre o chinês tradicional.
- Entradas ruins no CLI: sem argumentos (2), pasta inexistente (1), modelo truncado (1), entrada inexistente (1), entrada vazia (0, sem saída), linha única (0). Nenhum dos seis casos derrubou o `tc_translate`. Isso não vale para entrada ruim em geral.
- Limites encontrados e anotados em "O que não está coberto": UTF-16, par com idioma errado, código do CLI.

## Caminhos em disco (25/12)

Mesmo modelo de árabe (en-ar) carregado por caminhos diferentes, com `tc_translate` sobre `golden/smoke_en.txt`. Saída igual à do caminho direto em todos os casos, código 0:

- Pasta com acento e espaço (`Área Ação`), com o modelo por junção.
- Junção simples.
- Nome curto 8.3 (`MODELO~1`) apontando para pasta de nome longo.
- Caminho relativo a partir de outra pasta.
- Caminho longo, de 324 caracteres.
- Caminho UNC `\\localhost\C$\...`.

Limite: os casos usam junções, não cópias físicas com acento no nome do modelo. Não testados: volume sem letra, diferenças de maiúscula em pasta sensível a caixa, e o caso de duas chaves para a mesma pasta (\\localhost\C$ e C:) no cache.

## Checklist do nível 8 (com o autor presente)

Só com o Skyrim aberto e o autor no PC. O teste roda no perfil MmXJHs_Hg; nenhum outro perfil.

1. Conferir o perfil ativo no Vortex antes de abrir o jogo. Não trocar perfil por linha de comando.
2. Carregar o save correto: CONTINUAR ou o save rápido mais recente. Nunca o save antigo nem NOVO JOGO.
3. Árabe primeiro: abrir o MCM com as linhas de `golden/input_en.txt` que têm `{}`, `%d` e `#`. Conferir se o menu mostra os caracteres, sem quadrado vazio.
4. Conferir se as letras ligam corretamente (shaping). O Scaleform pode não ligar letras árabes; hoje isso não está confirmado.
5. Registrar: print da tela, linhas do log do MAT e o `Papyrus.0.log` depois do teste.
6. Só depois do árabe: urdu, marathi e chinês tradicional, um de cada vez.

Resultado: o nível 8 fecha quando o árabe passa nos itens 3 a 5. Sem essa confirmação, o árabe não vai para publicação.

### Resultado do nível 8 em 25/12 (teste parcial, só exibição de livro)

Feito com o autor no PC, no perfil MmXJHs_Hg (conferido no `vortex.log` antes do lançamento). O MCM não foi usado: o núcleo ainda não está ligado a nenhum mod. O teste foi com um livro do jogo base.

- Fonte: a base é o `fonts_en.swf` vanilla (extraído de `Skyrim - Interface.bsa`; o `fonts_futura.swf` citado na receita de 19/12 não existe mais em disco). Dentro dele, o chid 13 `SkyrimBooks_Gaelic` recebeu os glifos árabes do Noto Naskh Arabic (1,1 KB a mais no SWF, de 508.218 para 515.840 bytes). Salvo com Save as no scratchpad.
- Config: uma linha `fontlib` no topo do `fontconfig.txt`, o resto igual ao backup (hash `20fc7369…`). Chaves não trocadas.
- Texto: JSON do DSD em `SKSE\Plugins\DynamicStringDistributor\Skyrim.esm\` para o livro `0001ACEF|Skyrim.esm` (BOOK DESC), com três linhas árabes de `golden/output_en-ar.txt`.
- Save: CONTINUAR (a pergunta do jogo era "Continue from your last saved game?"). Não saí com save. Saí com `qqq`.
- Vista: o livro mostrou o texto árabe, sem quadrados. O texto original do livro não apareceu, então o DSD foi aplicado. A conexão entre as letras não foi confirmada por um falante nem por comparação com o texto de referência. Continua no item 4 do checklist.
- Desfeito: `fontconfig.txt` restaurado do backup, `Interface\CoreTeste` e o JSON de teste removidos. O FFDec foi fechado.

O que falta para o nível 8 fechar: confirmar a ligação das letras (item 4), e o teste pelo MCM com a linha de `golden/input_en.txt` que tem `{}`, `%d` e `#` (item 3).

### Ligação das letras, árabe, em 25/12 (item 4)

Referência: as três linhas do livro, do JSON de teste, desenhadas com HarfBuzz (`uharfbuzz`) sobre o Noto Naskh Arabic. Script: `scratchpad\ref_arabe.py`. Resultado: تمكين / المعوقين / عام, com as letras ligadas.

No jogo (perfil MmXJHs_Hg, mesmo método do nível 8):
- Texto normal: as três linhas aparecem com as letras ligadas, nas posições de ligação esperadas.
- Controle: o mesmo texto com U+200C (não-ligação) entre todas as letras. As letras saem separadas, com um quadrado no lugar do U+200C, porque a fonte embutida não tem esse glifo. O controle mostra que o jogo faz a ligação quando o texto permite.

Limite: a fonte do livro tem uns 11 px na tela. A conferência foi a olho, sem comparação pixel a pixel com a referência. Um falante nativo não leu a tela. O item 4 fica confirmado para o árabe no nível de "a ligação acontece"; a forma exata de cada letra não foi conferida.

Restaurado: `fontconfig.txt` (hash `20fc7369…`), `Interface\CoreTeste` e o JSON de teste removidos, jogo fechado com `qqq` sem salvar.

### MCM, item 3: não feito

Nenhum mod chama o núcleo (busca em `Mods\`, sem resultado fora do próprio `AutoTranslationCore`). O MCM usa a DLL própria `mcmat_translator.dll`. O teste pelo MCM depende de ligar o MCM ao núcleo, e isso ainda não foi feito. Fica para a Etapa 2.

### Resultado do nível 8 em 25/12 para urdu, marathi e chinês tradicional (teste parcial, só exibição de livro)

Mesmo método do árabe: perfil MmXJHs_Hg conferido no `vortex.log` antes de lançar, CONTINUAR com o save mais recente, console `player.additem 0001ACEF 1`, livro lido no jogo, saída com `qqq` sem salvar. Um idioma de cada vez; ao fim de cada um, `fontconfig.txt` voltou ao backup (hash `20fc7369…`) e os arquivos de teste saíram do jogo.

Base em todos: `fonts_en.swf` vanilla, chid 13 `SkyrimBooks_Gaelic`. Cada idioma recebeu só os glifos que aparecem no texto do livro, do TTF de `tests-fontes\`. Textos: as três primeiras linhas de `golden/output_en-{ur,mr,zh_hant}.txt`, no JSON do DSD para `0001ACEF|Skyrim.esm`.

| Idioma | Fonte embutida | Caracteres embutidos | Resultado no jogo |
|---|---|---|---|
| Urdu (ur) | NotoNaskhArabic.ttf | 14 | Três linhas em escrita arábica, sem quadrado. Letras ligadas na tela. |
| Marathi (mr) | NotoSansDevanagari.ttf | 15 | Três linhas em devanágari, com as sílabas compostas corretas, sem quadrado. |
| Chinês tradicional (zh_hant) | NotoSansCJKtc-Regular.otf | 9 | Três linhas: 啟用 / 身心障礙者 / 一般, sem quadrado. |

Limites do que foi visto:
- A conferência foi a olho, na tela. Não houve comparação com `golden/output_*.txt` caractere por caractere.
- O MCM não foi testado (item 3 do checklist), nos três idiomas.
- A ligação das letras do urdu, que é igual à do árabe, fica com o mesmo item 4 em aberto. A tela mostrou as letras ligadas, mas o Scaleform não foi comparado com um texto de referência.
- Nenhum falante nativo leu a tela. A revisão da tradução segue sem falante nativo.
- Os caracteres foram embutidos na lista do livro. Um texto maior pode precisar de glifos extras; o teste não cobre isso.

## Riscos e próximos passos, em ordem

1. Nível 7 para as línguas novas: pedir ao autor só os textos reais na própria língua (a revisão da tradução continua aqui, sem falante nativo) e revisar antes da Etapa 3, para comparar as saídas X-en com uma referência revisada.
2. Nível 8 (jogo), com o autor presente: livro de teste de cada língua com a receita de fontes da memória (fontlib + DSD). Começa pelo árabe.
3. Nível 9: quando o MCM migrar, repetir os níveis 1 a 3 com a DLL carregada pelo SKSE.
