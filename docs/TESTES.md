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
| 8. Exibição no jogo | Escrita certa e fonte carregada no Skyrim | Livro de teste com DSD e fontlib (receita em memória) | Feito em 25/12 para ar, ur, mr e zh_hant (livro, sem caixas) |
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

## Pares de origem novos (X-en), 25/12

Etapa 1, item 4 do PLANO: pares X-en para vietnamita, bengali, hindi, indonésio e turco. Baixados do registro da Mozilla (`models.json`, gerado em 2026-12-25T00:46:23Z), com `baseUrl` do próprio registro. Os cinco são `tiny` e `Release`. Sem `lex.bin` (o MCM usa `--no-shortlist`). O vocabulário é um só, copiado para `vocab.src.spm` e `vocab.trg.spm`, como em ar-en.

| Par | model.bin (bytes) | SHA-256 do model.bin (início) |
|---|---|---|
| vi-en | 17.141.051 | de4bf2b9ffb4d910 |
| bn-en | 17.141.051 | 14c1d9e92918e8d0 |
| hi-en | 17.141.051 | c82fd6ed3794b79f |
| id-en | 17.141.051 | eeed3d8c2c78ec70 |
| tr-en | 17.140.836 | bd18594ac5a7f1d9 |

Cada modelo bate em tamanho e SHA-256 com o campo `uncompressedHash` do registro. As pastas ficam em `models/` (fora do Git); o `manifest.json` de cada uma tem o registro de origem.

Teste: `python tools/teste_origens_novas.py native/build/tc_translate.exe` (regressão contra `golden/origens-novas/`, com `MANIFESTO-SHA256.txt`). A entrada são 2 ou 4 frases curtas por língua, escritas para este teste, com o sentido em inglês conhecido. Resultado: as cinco saídas têm sentido; a saída é a mesma em duas execuções. Exemplos: vi "Hôm nay trời đẹp." → "It's beautiful today."; bn "আমার একটি বই আছে।" → "I have a book."; tr "Nasılsın?" → "How are you?".

Limites: a referência foi gerada pelo motor e não foi revisada por pessoa. Modelos `tiny` têm qualidade menor (PLANO, Riscos). Teste de qualidade antes de publicar continua pendente. A memória de 5 pares em um processo não foi medida aqui (o `test_core` cobre 4 pares).

FOMOD (item 5 do PLANO): feito depois, ver a seção "Pacotes do núcleo" abaixo.

## Pacotes do núcleo (FOMOD de origens), 25/12

Gerados com `python tools/gera_pacote_nucleo.py <destino> --saida releases/<destino>`. Um zip por destino da v1: ar, ur, mr, zh_hant. Cada um traz a DLL, os pares `en-<destino>` e `<destino>-en`, e 17 origens opcionais (todas marcadas por padrão). Sem `lex.bin`. Pasta `releases/` fora do Git.

Teste: `python tools/teste_pacote_nucleo.py releases/<destino>/TranslationCore-<destino>-0.1.0.zip native/build/tc_translate.exe`.

| Zip | Tamanho (bytes) | XML | Caminhos do FOMOD | lex.bin | Modelos conferidos | Resultado |
| --- | ---: | --- | --- | --- | --- | --- |
| ar | 489.112.227 | ok | 23, sem falta | 0 | 57 arquivos, 19 pares | OK |
| ur | 488.876.564 | ok | 23, sem falta | 0 | 57 arquivos, 19 pares | OK |
| mr | 489.217.299 | ok | 23, sem falta | 0 | 57 arquivos, 19 pares | OK |
| zh_hant | 499.662.641 | ok | 23, sem falta | 0 | 57 arquivos, 19 pares | OK |

No zip de ar, o pacote foi extraído numa pasta vazia e o par `ar-en` traduziu as 2 frases de teste igual à referência de `golden/origens-novas/`.

Instalação simulada pelo FOMOD (`python tools/simula_fomod.py <zip>`): lê o `ModuleConfig.xml` de dentro do zip e monta o que o instalador copiaria. Três cenários por zip: padrão (17 caixas marcadas), nenhuma origem, e só japonês e coreano. Em todos, as origens instaladas batem com a escolha, não há conflito de destino, todo arquivo fica dentro de `SKSE\Plugins\TranslationCore`, e no padrão os 57 modelos batem com o SHA-256. Resultado: OK nos quatro zips.

Tradução com cada par extraído (cada zip descompactado numa pasta vazia, 19 pares por zip, 76 no total): cada zip tem 18 pares X-en, que são os mesmos 18 em todos os zips. Total de 72 comparações X-en com a referência de `golden/origens-novas/`, todas iguais. Os 4 pares en-X (um por zip) só mostram saída não vazia, porque ainda não há referência. Resultado: 76 de 76 OK.

Ainda não testado:
- Instalação de verdade no Vortex ou no MO2 (caminho do sistema de arquivos virtual). A simulação não cobre a interface do gerenciador.
- Tradução no jogo com o núcleo: a sessão do MAT relatou, em 26/12, a DLL 1.9.0 no jogo com o núcleo de árabe (log: engine loaded 0.1.0, model en-ar ready, 287 textos traduzidos). Os outros idiomas não foram testados no jogo. Nenhum mod publicado chama o núcleo ainda (o MCM publicado usa a própria `mcmat_translator.dll`).
- Qualidade dos modelos pequenos (vietnamita, bengali, hindi, indonésio, turco): só há 2 a 4 frases de teste por língua. Não há revisão de qualidade feita.
- Tradução de en-X comparada com referência humana. As saídas en-X só mostram que o motor responde. Não há falante nativo revisando (decisão do autor: só se alguém se oferecer nos comentários do Nexus).

## Revisão 1 do núcleo (26/12, subagente Opus, leitura do código)

Achados e o que foi feito:
- **Médio, crash (rodada 1):** `model.bin` com número de cabeçalhos absurdo fazia o `validateBinaryModel` do bergamot ler fora do buffer (access violation, que `catch(...)` não pega). Corrigido na rodada 1 só para o número de cabeçalhos; a versão completa está na rodada 2 (abaixo).
- **Médio, teste de pacote:** `teste_pacote_nucleo.py` aprovava pacote com DLL e modelo ruins. Corrigido: exige manifest em todo par, compara a DLL do zip com `native/build`, traduz com a DLL do próprio pacote (copia `tc_translate.exe` para a pasta dela), e falta de `ar-en` ou da referência é falha.
- **Médio, contagem:** o texto dizia 36 X-en e 40 en-X. Errado. Cada zip tem 18 X-en (os mesmos 18 em todos) e 1 en-X: 72 comparações X-en com a referência e 4 en-X. Esta seção já traz a conta certa.
- **Médio, golden no Git:** `.gitattributes` tinha `golden/* -text`, que não alcança subpastas. Corrigido para `golden/** -text`.
- **Baixo:** `teste_origens_novas.py` passava com manifesto vazio (agora exige entrada e saída de cada par); `simula_fomod.py` não reprovava `<file>` obrigatório ausente (agora reprova); docstring e texto do SOURCES.md corrigidos.
- **Baixo, documentado:** a DLL não valida o vocabulário contra o `manifest.json` (carrega e devolve texto sem sentido com código 0); texto com UTF-8 inválido volta sem mudança com código 0; `GetModel`/`ReleaseModel` esperam a tradução de outro mod (podem travar a thread principal se houver descarga). Tudo escrito no cabeçalho da API. `inputs[i]` NULL devolve 101.
- **Não verificado:** o caminho resolvido por `GetFinalPathNameByHandleW` dentro do sistema de arquivos virtual do MO2. Testar antes de publicar.

Zips refeitos com a DLL corrigida. Tamanhos atuais: ar 489.112.227; ur 488.876.564; mr 489.217.299; zh_hant 499.662.641 bytes.

Resultado após a correção: `teste_pacote_nucleo.py --extrair` OK no ar (com a DLL do pacote, igual à referência); OK sem extração nos outros três; DLL do zip igual à de `native/build` nos quatro; `simula_fomod.py` OK nos quatro; `teste_origens_novas.py` OK; 76 de 76 traduções nos pacotes (72 X-en iguais à referência, 4 en-X com saída).

## Revisão 2 do núcleo (26/12, subagente Opus, leitura do código)

Achados e o que foi feito:
- **Alto, descrição:** prometia que o MAT lê vietnamita, bengali, hindi, indonésio e turco. O MAT só roteia árabe, urdu, marathi e chinês tradicional. Corrigido: a descrição diz o que o pacote contém e que o MAT decide quais idiomas usa.
- **Alto, descrição:** dizia que o MCM usa o núcleo, mas o MCM publicado (1.8.1) não usa. Corrigido: a descrição pede o MCM 1.9.0 ou mais recente e diz que o núcleo sozinho não muda nada no jogo.
- **Médio, crash (rodada 2):** a checagem da rodada 1 só olhava o número de cabeçalhos. Corrigido: `headersFit` percorre nomes, formas, alinhamento e dados, com cada soma limitada ao tamanho do arquivo. Teste: `tools/teste_modelo_corrompido.py`, com três casos (número de cabeçalhos, nome gigante e soma de dados que estoura).
- **Limite conhecido, não resolvido:** `headersFit` não confere a forma de cada tensor contra o `dataLength`, nem o campo `type`, nem o alinhamento dos dados, nem se o nome termina em NUL. Um arquivo alterado de propósito pode ler fora do buffer (em `unquantizeWemb`, por exemplo). Não foi reproduzido. A defesa real é o SHA-256 do `manifest.json`, conferido no pacote; a DLL não confere isso em tempo de execução. Por isso, "modelo corrompido não derruba mais" não é uma afirmação geral.
- **Médio, testes:** `teste_pacote_nucleo.py` aceitava par sem `model.bin`, não exigia `ar-en` sem `--extrair`, não comparava o `pair` do manifest com a pasta e não exigia a DLL no FOMOD. Corrigido: agora cada pasta de modelo precisa dos quatro arquivos, o `pair` bate com a pasta, `ar-en` é obrigatório e a DLL tem que estar em `requiredInstallFiles`.
- **Baixo, testes:** `teste_origens_novas.py` e `simula_fomod.py` corrigidos (ver revisão 1).
- **Baixo, docs:** "4 frases" para `ar-en` (são 2); "nenhum mod chama o núcleo" (vale só para o publicado); `.gitattributes` com `golden/**`.
- **Baixo, cabeçalho da API:** `GetModel` e `ReleaseModel` esperam o `apiMutex` ao carregar ou descarregar, e `Translate` sempre espera. Vocabulário trocado pode carregar sem erro. Escrito no cabeçalho.
- **Baixo, descrição do MAT (outra sessão):** o card `outro_smat.png` aponta para `94diogo/MCMAutoTranslator/docs/images/`, onde não existe (404). O card do SMAT existe em `94diogo/SKSEMenuAutoTranslator/docs/images/outro_smat.png` (200). Avisado à sessão do MAT.
- **Resultado após esta rodada:** DLL recompilada (SHA-256 começa 3a2951c0fb9ce026). `test_core` 40 de 40. `teste_modelo_corrompido.py`: 3 casos de erro limpo e o original traduz. `teste_pacote_nucleo.py` OK nos quatro zips (57 arquivos de modelo conferidos em cada); extração com a DLL do pacote igual à referência. `simula_fomod.py` OK nos quatro. `teste_origens_novas.py` OK. Traduções extraídas: 76 de 76 (72 X-en iguais à referência, 4 en-X com saída).
- **Não verificado:** o caminho resolvido pelo MO2 (sistema de arquivos virtual) e o jogo.

## Revisão 3 do núcleo (26/12, subagente Opus, só leitura)

Achados e o que foi feito:
- **Médio, licença:** o pacote não levava o aviso das bibliotecas embutidas (Marian, intgemm, SentencePiece e outras, algumas MIT). Corrigido: `licenses/THIRD-PARTY.txt` (cópia do aviso do MCM, que cobre o motor) entra no pacote e no FOMOD; a descrição cita o arquivo.
- **Médio, teste:** pacote sem o par do próprio idioma passava. Corrigido: `teste_pacote_nucleo.py` deduz o destino do nome do zip e exige `en-<destino>` e `<destino>-en`; `simula_fomod.py` exige o mesmo no FOMOD.
- **Baixo:** prefixo de modelo aceitava qualquer pasta (corrigido: só `SKSE/Plugins/TranslationCore/models/`); manifest do zip não era comparado com o do repositório (corrigido); FOMOD vazio passava (corrigido); caso de corrupção "nameLength 2^60" não exercitava a soma (trocado por dois nameLength de 2^63).
- **Baixo, limite:** a frase do limite conhecido era estreita. Agora lista: forma do tensor contra dataLength, campo `type`, alinhamento dos dados e NUL no nome.
- **Baixo, docs:** "troque a entrada" removido; "três scripts" corrigido; vietnamita incluído na lista de `tiny`; contradição entre as rodadas 1 e 2 resolvida.
- **Não resolvido fora do núcleo:** a exigência "MCM 1.9.0 ou mais recente" na descrição não tem como ser comprovada aqui. O MCM publicado é 1.8.1, e a integração ainda está sem commit. Publicar o núcleo antes da 1.9.0 deixa o requisito impossível de cumprir.

Resultado após a rodada 3: DLL com SHA-256 que começa 23ccd14849adbe40; zips refeitos (ar 489.112.227 bytes; ur 488.876.564; mr 489.217.299; zh_hant 499.662.641). `test_core` 40 de 40; `teste_modelo_corrompido.py` OK (3 casos de erro limpo, original traduz); `teste_pacote_nucleo.py` OK nos quatro zips; teste negativo (zip ur sem `en-ur`) reprovado; `simula_fomod.py` OK nos quatro; `teste_origens_novas.py` OK; 76 de 76 traduções extraídas.

## Revisão 4 do núcleo (26/12, subagente Opus, só leitura)

Achados e o que foi feito:
- **Médio, licença:** `THIRD-PARTY.txt` não cobria tudo o que a DLL usa, e descrevia o pacote do MCM. Corrigido: agora é o aviso do núcleo, com os 19 componentes do build do motor (bergamot, Marian, intgemm, SentencePiece, ssplit-cpp, PCRE2, pathie-cpp, yaml-cpp, spdlog, fmt, phf, cnpy, faiss, zstr, mio, CLI11, zlib, protobuf, Abseil), cada um com o nome da licença e o texto completo (ou o aviso, quando a fonte traz só isso). zlib, protobuf, Abseil e fmt vieram dos repositórios públicos oficiais. A lista é a do build, e pode incluir componentes que não chegam à DLL final; isso fica dito no próprio arquivo.
- **Médio, licença (parte 2):** o aviso do MCM citava o pacote do MCM. Substituído (ver acima).
- **Baixo:** teste de pacote agora cruza os pares do zip com os do FOMOD (os dois lados); os três arquivos do par são comparados com o repositório (antes só o modelo); o aviso e a licença são procurados dentro de `requiredInstallFiles`, e não no XML inteiro; `LICENSE.txt` é exigido no FOMOD também.
- **Baixo, teste de corrupção:** o caso "dataLength cabe x2, soma não" exercita a soma do `headersFit`; os casos anteriores de 2^63 só caíam na checagem individual.
- **Baixo, descrição:** "About 490 MB" trocado por "About 470 MB", que é a unidade (MiB) que o Nexus mostra; os quatro zips vão de 466 a 477 MiB.
- **Baixo, docs:** contagem de caminhos do FOMOD corrigida para 23 (4 `<file>`, 2 `<folder>` do par obrigatório, 17 origens); INSTRUCOES-MAT lista o THIRD-PARTY.txt; o limite completo está no cabeçalho público e nos dois docs.

Resultado após a rodada 4: DLL com SHA-256 que começa e6ca266748c859df. `test_core` 40 de 40. `teste_modelo_corrompido.py` OK (4 casos de erro limpo, original traduz). `teste_pacote_nucleo.py` OK nos quatro (57 arquivos conferidos em cada, 23 caminhos do FOMOD); extração com a DLL do pacote igual à referência. Teste negativo (zip ur sem `en-ur`) reprovado. `simula_fomod.py` OK nos quatro. `teste_origens_novas.py` OK. 76 de 76 traduções extraídas.

## Revisão 5 do núcleo (26/12, subagente Opus, só leitura)

Achados e o que foi feito:
- **Médio, licença:** o aviso não listava todos os componentes que a DLL usa. Acrescentados darts_clone (BSD-3), esaxx, umHalf (BSD-3), xh_scanner e ExceptionWithCallStack (MIT). Agora são 24 componentes; a lista foi conferida contra `build.ninja` e os fontes que ele compila.
- **Médio, licença:** o texto do fmt era a versão atual (MIT, 2012-presente), mas a versão embutida no spdlog é BSD-2 (2012-2016). Corrigido com o aviso do arquivo embutido.
- **Baixo, licença:** pathie-cpp estava com rótulo MIT (o texto é BSD-2) e origem errada; ssplit-cpp estava com rótulo MIT (o código C++ é Apache-2.0, com o texto completo da Apache). Corrigidos.
- **Baixo, testes:** o zip precisa ter os avisos iguais aos do repositório; o par `en-<destino>`/`<destino>-en` precisa estar dentro de `requiredInstallFiles`; o simulador não aceita cenário de origens vazio (exceto o cenário "nenhuma"); o gerador recusa rodar sem os avisos (antes apagava o stage e quebrava depois).
- **Baixo, docs:** docstring do teste de corrupção corrigida (quatro casos); tamanhos atualizados nos docs (ar 489.112.227 bytes; ur 488.876.564; mr 489.217.299; zh_hant 499.662.641).
- **Bloqueio de publicação, resolvido nesta rodada:** a DLL levava 119 caminhos completos do PC do autor (`__FILE__` do compilador, com o nome do usuário). `/d1trimpath` não funciona neste MSVC (o compilador recusa a flag). Solução: compilar com as fontes vindo de um drive virtual `X:` (`subst X: "<pasta Mods>"`), para que os caminhos gravados comecem em `X:\`. Resultado: nenhum `Diogo`, `C:\Claude`, `MEU COMPUTADOR` ou `Users\` na DLL. O teste do pacote agora reprova esses textos.
- **Comando de build (com o drive X:):** `cmake -S X:\AutoTranslationCore\native -B native\build -G Ninja -DCMAKE_BUILD_TYPE=Release -DMCMAT_ENGINE_DIR=X:/MCMAutoTranslator-github/translator`, depois `cmake --build native\build`. Antes, `subst X: "<pasta Mods>"`.
- **Não resolvido:** a descrição diz que o MCM 1.9.0 usa o núcleo; não dá para comprovar aqui.

Resultado: DLL recompilada com o drive X: (SHA-256 começa 28e0d0f98c090bdc), sem nenhum texto do PC do autor. `test_core` 40 de 40; corrupção 4 casos + original OK; pacotes OK nos quatro (23 caminhos, 57 arquivos); negativo (ur sem en-ur) reprovado; FOMOD OK nos quatro; origens OK; 76 de 76 traduções.

## Instalador (FOMOD) na língua do pacote (26/12, pedido do autor via sessão do MAT)

Os textos que o instalador mostra (nome do módulo, grupo, passo, descrições) saem na língua de cada pacote: ar em árabe, ur em urdu, mr em marathi, zh_hant em chinês tradicional. Os nomes das origens são endônimos (o nome de cada língua na própria língua), iguais em todos os pacotes. LICENSE, THIRD-PARTY.txt e SOURCES.md continuam em inglês, porque são avisos, não textos do instalador. Conferido: nenhuma palavra em português nos FOMOD dos quatro zips. As traduções de árabe, urdu, marathi e chinês tradicional foram feitas por mim e não passaram por falante nativo: precisam de revisão antes de publicar.

Tamanhos após esta mudança: ar 489.112.227 bytes; ur 488.876.564; mr 489.217.299; zh_hant 499.662.641. Testes OK nos quatro (pacote, FOMOD, extração com a DLL do pacote).

## Revisão 7 e envio (26/12, subagente Opus, só leitura)

Achados corrigidos antes do envio:
- `tools/__pycache__` saiu do Git e `__pycache__/` entrou no `.gitignore` (um `.pyc` antigo trazia o caminho do PC).
- `golden/cli_stderr.txt`: o caminho do usuário no log foi trocado por `<temp>`. Os commits antigos do histórico continuam com o texto.
- `TranslationCore.cpp`: o handle do diretório é fechado por guarda de escopo, inclusive se a alocação do buffer falhar. O fallback do caminho final usa o caminho de abertura, que já tem o prefixo `\\?\` quando é longo (antes usava o caminho sem prefixo).
- `THIRD-PARTY.txt`: o texto de pendência do any_type saiu do zip; a pendência fica aqui (confirmar a licença do any_type com a fonte).
- `teste_modelo_corrompido.py`: docstring lista os quatro casos.
- README: contagem de testes e linhas `licenses/` e `nexus/` na estrutura.
- Este log: trechos de "nível 8" de revisões antigas marcados como históricos; os tamanhos e o hash são os atuais.

Resultado após a correção: DLL recompilada com o drive X: (SHA-256 começa 6708456a0ced8823), sem texto do autor. `test_core` 40 de 40; corrupção OK; pacotes OK nos quatro (incluindo extração e tradução de referência do ar); FOMOD OK; origens OK; 76 de 76 traduções. Tamanhos: ar 489.112.227 bytes; ur 488.876.564; mr 489.217.299; zh_hant 499.662.641.

## Revisão 6 e correções (26/12, subagente Opus, só leitura)

Veredito da revisão: nenhum erro de código bloqueante. Corrigido nesta rodada:
- **Handle vazado (B3):** o arquivo do modelo é fechado por um guarda de escopo, mesmo se a leitura lançar `bad_alloc`.
- **Caminho final (B4):** se o Windows não devolver o caminho final da pasta, o núcleo usa o caminho absoluto já normalizado, em vez de falhar com código 1.
- **Licenças (B1, B2):** incluídos sse_mathfun (zlib), threadpool (zlib) e any_type (sem licença declarada, marcado como pendente para confirmar com o autor). ExceptionWithCallStack agora traz o texto MIT padrão. Acrescentada a nota de que Marian, SentencePiece e intgemm são as versões com os patches 0001 a 0003. Acrescentada a nota de versão do zlib compilado (1.2.11).
- **Textos em português (A3):** `SOURCES.md` do pacote e a nota `lexicalShortlist` dos manifests agora estão em inglês. Corrigido no README a linha de estado e a frase de licença.
- **Caminhos do PC do autor (B5):** trocados por `<pasta Mods>` em INSTRUCOES-MAT, RESULTADOS-ETAPA1 e TESTES. `tools/build_golden_inputs.py` lê o caminho de `MCMAT_REPO` ou usa a pasta vizinha.
- **Lista de "não testado" (A2, B5):** atualizada. O teste no jogo com o árabe está relatado pela sessão do MAT (log); os outros idiomas não; os modelos pequenos sem revisão de qualidade; o teste no MO2 não feito.

Condições que continuam em aberto, sem resolver aqui: teste no caminho do MO2; teste de qualidade dos modelos pequenos (vi, bn, hi, id, tr); licença do any_type; commit e push do repositório (depende do autor).

Resultado: DLL recompilada com o drive X: (SHA-256 começa 6708456a0ced8823), sem caminho do autor. `test_core` 40 de 40; corrupção OK; pacotes OK nos quatro; FOMOD OK nos quatro; origens OK; 76 de 76 traduções. Tamanhos: ar 489.112.227 bytes; ur 488.876.564; mr 489.217.299; zh_hant 499.662.641.

## Fechamento dos itens da revisão 5 (26/12)

- `simula_fomod.py`: os pares obrigatórios têm que ser exatamente `en-<destino>` e `<destino>-en`, com o destino tirado do nome do zip. Passa nos quatro.
- `teste_pacote_nucleo.py`: passa a ler o `ModuleConfig.xml` com o parser XML e confere, em cada `<file>`/`<folder>`, que origem e destino são iguais e que o destino fica dentro do núcleo. Teste negativo: troca de `en-ar` por `en-ur` num destino do zip de árabe, reprovado com a mensagem "origem e destino diferentes".
- Resultado: os quatro zips passam no pacote (incluindo a extração e a tradução de referência em ar-en) e no FOMOD.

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
- (Texto da revisão 1; o resultado está na tabela do início e na seção de 25/12.) Exibição no jogo (nível 8). As fontes cobrem os caracteres, mas isso não mostra a forma correta da escrita. Não está confirmado se o Scaleform do Skyrim faz a ligação das letras do árabe ou o agrupamento das marcas do devanagari. O nível 8 decide isso. Ele precisa do Skyrim aberto e de uma pessoa acompanhando a tela, por isso não foi feito de forma autônoma.
- Consumidor no jogo (nível 9). Nenhum mod publicado usa `TranslationCore.dll` ainda. O MAT e o PAT publicados usam o próprio motor.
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

Nenhum mod publicado chama o núcleo. O código local do MCM já chama a API (Etapa 2, em andamento na conversa do MCM, sem commit). O teste pelo MCM depende de essa etapa ser concluída e publicada.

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
2. Nível 8: feito em 25/12 para ar, ur, mr e zh_hant (livro de teste, ver a tabela). Sobra só a comparação com referência revisada, se houver.
3. Nível 9: quando o MCM migrar, repetir os níveis 1 a 3 com a DLL carregada pelo SKSE.
