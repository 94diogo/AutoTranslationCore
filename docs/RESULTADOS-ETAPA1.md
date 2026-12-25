# Etapa 1 (núcleo v1): resultados

Data: 25/12/2026. Escopo: `native/` (API v1 e cache de modelos por par) e os pares das quatro línguas novas.
Nada foi publicado, nenhum mod foi alterado e nada foi commitado. A cópia de `native/include/mcmat_translator.h` tem uma alteração: o bloco `MCMAT_STATIC_ENGINE`, que impede a exportação das funções `mcmat_*` pela DLL do núcleo. O motor do MCM em si não foi modificado.

## 1. O que existe

- API v1 (`native/include/TranslationCore.h`): `TC_GetApi(1)` devolve `Version`, `GetModel`, `ReleaseModel`, `Translate`, `Free`, `LoadedCount` e `Loaded`. A v1 ainda não foi publicada, então ainda pode mudar.
- Cache de modelos por par (`native/src/TranslationCore.cpp`): um modelo por par. Cada `GetModel` devolve um handle novo, e o par sai do cache quando não tem handle nem `Translate` em andamento, e só se o cache passa de 3 pares ou se o motor falhou. Sai o que foi usado há mais tempo.
- Carga fora da trava do núcleo. Ver a limitação 4.1 abaixo: o motor tem trava própria.
- Motor: `mcmat_translator.cpp` e `mcmat_sgemm.cpp` vêm do translator do MCM. O núcleo compila as mesmas fontes, com as mesmas definições e flags do motor, mais `/EHs /EHc-` no alvo inteiro (rodada 7).
- Pares em `models/` (pasta ignorada pelo Git): `ar-en`, `en-ar`, `ur-en`, `en-ur`, `mr-en`, `en-mr`, `zh_hant-en`, `en-zh_hant`, cada um com `manifest.json` (tamanho e SHA-256).

## 2. Testes

`test_core` com 6 argumentos (o par en-pt do MCM e três pares extras): 40 checagens, todas PASS. Saída 0, sem queda ao sair. Se a pasta de caminho longo não puder ser criada, o teste imprime PULADO e sai com código 3.

| Grupo | O que cobre |
| --- | --- |
| Mesmo modelo | Segunda chamada, barra final, caixa diferente (maiúsculas), caminho com `\.\`, caminho longo acima de MAX_PATH |
| Golden set | 42 de 42 linhas iguais ao `output_en-pt.txt` |
| Falhas | Pasta inexistente (com um par no cache), pasta sem modelo e `model.bin` corrompido (com cache cheio) não expulsam ninguém; caminho não UTF-8 falha sem derrubar |
| Handles | Dois handles do mesmo par: soltar um duas vezes não tira o outro. Com o par ainda no cache, o handle solto não traduz (código 1) |
| LRU pela liberação | Cache {A,C,D}; C, D e A soltos nessa ordem; B entra e tira C. Se `ReleaseModel` não atualizasse o uso, o teste falha |
| Limite | Com A, B, C e D em uso, nenhum sai (4 pares); soltar B tira o excedente |
| Uso durante tradução | Soltar o handle com tradução em curso não tira o par do cache; a tradução termina com todas as linhas; ao terminar, o par solto sai (excedente) |
| Concorrência | Dois threads pedem C, que estava fora do cache: cada um recebe handle próprio, os dois traduzem igual, e C está no cache com o limite respeitado. Não prova carga única (não há contador de cargas) |

`tc_translate` com os quatro pares novos: 8 textos de menu em inglês (para cada língua) e 3 linhas nativas em `ar-en` (árabe, hindi e alemão). Saída em cada escrita, sem erro, e código 0 ao sair.

Amostra (inglês para cada língua):
- "Iron Sword": ar "السيف الحديدي", ur "لوہے کی تلوار", mr "लोखंडी तलवार", zh_hant "鐵劍".
- "General": ar "عام", ur "جنرل", mr "जनरल", zh_hant "一般".

Em `ar-en`, só o árabe foi traduzido ("What do you want?"). Hindi e alemão voltaram iguais, porque o par não os reconhece. `ur-en`, `mr-en` e `zh_hant-en` foram carregados e rodaram, mas a entrada de teste não tinha texto nessas línguas. Esse é o teste de smoke. A ida e volta de 42 linhas está em `docs/TESTES.md`. Não há tradução revisada para elas.

Não cobertos por teste automático:
- modelo com falha do motor (códigos 3 e 103), e exceção virando código 9: precisam de motor que falhe de propósito. A exceção foi verificada só com motor falso, na rodada 7, com as flags do CMake;
- falta de memória em qualquer ponto do núcleo (verificada só com motor falso);
- junção, link, nome 8.3 e caixa diferenciada em disco; pasta com acento em disco;
- caminho relativo acima de MAX_PATH; compartilhamento `\\localhost\C$`, que gera chave diferente do caminho local;
- atualização de uso só em `Translate`, ou só no acerto de `GetModel`: retirar qualquer uma passa com 40 PASS;
- carga única de um par: não há contador de cargas. A checagem do caminho com barras normais confere só o conjunto do cache; uma carga extra passaria despercebida.

Testes novos desta data (25/12, depois da rodada 16): cobertura de fontes para ar, ur, mr e zh_hant com `tools/teste_cobertura_fontes.py`, medida de memória por número de pares, golden de regressão das quatro línguas novas (`tools/teste_golden_novas.py`) e ida e volta X-en de 42 linhas. Detalhes e ressalvas em `docs/TESTES.md`.

## 3. Achados e correções

### Rodada 1 (subagente Opus)

1. Exceção saía pela API C. Agora toda função captura exceção. Mensagem em buffer fixo.
2. LRU ordenava pelo pedido. Agora o uso conta em `GetModel`, `Translate` e `ReleaseModel`.
3. Pedido que falhava expulsava modelo bom. Agora os arquivos são conferidos antes de qualquer mudança no cache, e a expulsão só acontece depois de a carga dar certo.
4. Mesma pasta gerava chaves diferentes. A chave vem do caminho final que o Windows devolve (`GetFinalPathNameByHandleW`), com a caixa convertida por `CharLowerBuffW`.
5. Carga segurava a trava do núcleo. Corrigido no núcleo; ver 4.1 para o que ainda segura.
6. Modelo com falha ficava no cache. Falha do motor (códigos 2, 3 e 5) marca o modelo. Ele sai quando ninguém usa, e o próximo pedido recarrega.
7. Soltar duas vezes. Só se o ponteiro ainda estiver no cache; caso contrário a chamada é ignorada.
8. Saída em falha. `outputs[]` fica NULL e as strings já traduzidas são liberadas.
9. Versão. `Version` informa `motor mcmat 1.0.1`.
10. Build. As definições e flags do motor chegam ao núcleo. A DLL exporta só `TC_GetApi` (conferido com `dumpbin`).

### Rodada 2 (subagente Opus)

- Caminho longo (A4). Agora o caminho recebe `\\?\` quando passa de 240 caracteres. O teste de caminho longo passou.
- Pedido com pasta sem modelo expulsava modelo bom (A2). Corrigido: arquivos conferidos antes; expulsão só depois da carga.
- Entrada presa em "carregando" (A6). Um guarda RAII desfaz a entrada se a função sair antes de confirmar.
- Uso após liberação em excesso (A3). `Translate` confere que o handle ainda existe e marca `inUse` durante a chamada. Se o handle já foi solto, a chamada devolve código 1. Limitação que sobrava, o endereço reaproveitado, foi resolvida na rodada 4 com handles que nunca se reaproveitam.
- Código de erro do motor colidia com o do núcleo (A18). Códigos do motor agora são 100 + r. Ex.: 105 é exceção dentro do motor (o catch de `mcmat_translate`).
- Liberação do motor no caminho de erro (A12). `TcModel` descarrega o motor no destrutor.
- Mensagem de erro alocando dentro do catch (A11). Mensagens vão para buffer fixo.
- `LoadedCount` contava pares carregando (A21). Agora não conta.
- Teste de LRU não pegava o bug antigo (A5). O teste agora segue o cenário do relatório: sem a atualização de uso, A sai, e o teste falha.
- Documentos (A15 a A23). Contagem de checagens e número de argumentos corrigidos. Afirmação de ar-en corrigida (seção 2). Códigos de erro e funções da API descritos como estão no código. Negrito de item de lista removido.

### Rodada 3 (subagente Opus)

- Processo caía ao sair com modelo no cache (achado grave). O mapa, `g_mu` e `g_cv` agora são alocados e nunca destruídos. O destruidor de `TcModel` continua e só roda em descargas normais. `test_core` e `tc_translate` saem com código 0.
- Soltar durante uma tradução destruía o modelo em uso. Agora há um contador `inUse`, separado de `refs`. Só `Translate` mexe nele. Modelo com `inUse > 0` nunca sai.
- Liberação ao fim de `Translate` não limpava o cache (modelo com falha ou excesso ficava). Agora `Translate` usa a mesma regra de `ReleaseModel` (`DropIfIdleLocked`).
- Carga que ia falhar expulsava modelo bom quando outra carga estava em andamento: o limite agora conta só pares carregados.
- Caminho longo falhava com barra normal, com `..` e com caminho relativo. Agora o caminho é normalizado com `GetFullPathNameW` antes do prefixo.
- Teste não avisava quando o caminho longo era pulado. Agora o resumo mostra os pulados, e o código de saída é 3 nesse caso.
- Erro na carga devolvia 2 sempre. Agora devolve o código real.
- Vetor de modelos expulsos reservado antes de qualquer troca de estado. Falta de memória ali não deixa entrada sem dono.

### Rodada 4 (subagente Opus)

- Soltar o mesmo handle duas vezes tirava a referência de outro dono do mesmo par (achado 1). Agora cada `GetModel` devolve um handle novo, guardado num mapa de handles que nunca se reaproveitam. Soltar de novo é ignorado. `Translate` com handle solto devolve código 1.
- O teste de LRU comparava endereços, e o alocador pode devolver o mesmo endereço (achado 2). Agora o teste usa `Loaded(pasta)`, sem comparar endereço. A função `Loaded` foi acrescentada à tabela da v1, que ainda não foi publicada.
- O teste de carga concorrente não carregava nada, porque B já estava no cache (achado 3). Agora usa C, que está fora do cache antes da carga.
- O teste usava funções ANSI com caminho UTF-8 e não conferia as cópias (achado 4). Agora usa funções wide, confere cada cópia, e o caso de `model.bin` corrompido exige código 2 com mensagem de carga.
- Pasta de teste ficava para trás quando um teste falhava no meio (achado 5). As pastas são registradas antes de criadas e limpas ao sair. `vocab.trg.spm` é opcional, como no núcleo. Se o processo cair, a limpeza não roda.
- Liberação de `outputs[]` se algo lançar depois da tradução (achado 6): resolvido na rodada 6, junto com a exceção do motor.
- Textos que não batiam com o código (achado 7): "segura uma referência" virou `inUse`; o comentário sobre descarga da DLL agora diz que não está coberto.
- Limitação de caminho (achado 8): `\\localhost\C$` e o caminho local geram chaves diferentes e carregam o modelo duas vezes. Registrado na seção 4.2.
- Escrita (achado 9): fechos negativos, negrito em item de lista e títulos trocados.

### Rodada 5 (subagente Opus)

- Falta de memória depois da carga descarregava o motor com `g_mu` presa (achado 1). O guarda de carga agora tira a entrada do mapa sob `g_mu` e destrói o objeto fora dele. Comentário corrigido.
- Teste de handle solto não cobria o caso do par ainda no cache (achado 2). Agora testa o handle A1 com A2 vivo.
- Pastas de teste: registradas antes de criadas, e aviso se não der para apagar (achado 3). A pasta que ficou de uma execução que caiu é reaproveitada na próxima.
- Tabela de testes descrevia a versão antiga (achado 4). Reescrita.
- `inUse` sem teste (achado 5): listado como limitação, porque o `apiMutex` impede o teste de expor o caso.
- Textos (achado 6): saída do cache, código 1 e a limitação de endereço corrigidos.
- Negrito em item de lista no DESIGN.md (achado 7) removido.

### Rodada 6 (subagente Opus)

- Exceção que escapava do motor deixava `inUse` preso e podia travar o par (achado 1). `TranslateImpl` captura a exceção, libera `outputs[]` e marca o modelo com falha. `inUse` agora é desfeito por um guarda RAII, que também roda em exceção. O núcleo compila com `/EHs /EHc-` (ver rodada 7: só `/EHs` não bastava). O `catch` do motor não foi alterado, para o arquivo continuar igual ao do MCM.
- `Translate(NULL, ...)` não zerava `outputs[]` (achado 2). Agora zera antes de testar o handle.
- `ReleaseModel` podia deixar o par acima do limite se faltasse memória depois de `refs--` (achado 3). Agora reserva o vetor antes da trava. Se faltar memória ali, nada muda e o handle continua vivo.
- Teste de uso durante tradução (achado 4): adicionado. A tradução roda com um lote longo, o handle é solto no meio, e o par continua no cache. Conferido na rodada 7: sem `inUse`, o teste falha.
- Caminho longo com barras normais (achado 5): a checagem agora confere que o conjunto do cache não muda. Não prova que nenhuma carga aconteceu.
- Pasta `tc_test_corrompido` registrada antes de criada (achado 6).
- Textos (achado 7): cache acima do limite explicado no cabeçalho e no DESIGN; rodadas em ordem; linhas da tabela unidas; pasta com acento listada uma vez.

### Rodada 7 (subagente Opus)

- `/EHs` sozinho não valia: o `/EHsc` de `CMAKE_CXX_FLAGS` e das flags do motor continuava, e o MSVC seguia tratando `extern "C"` como sem exceção (achado 1). A correção da rodada 6 não estava na DLL. Agora o alvo usa `/EHs /EHc-`. O aviso D9025 que aparece é esperado. Com as flags do alvo, o motor falso confirmou: código 9, `outputs[]` NULL, o próximo `Translate` devolve 3, e a recarga funciona depois de soltar.
- O caso 10 não conferia que o par sai ao fim da tradução (achado 2). Agora confere `Loaded(sA) == 0` e 3 pares no cache. Total: 38.
- Textos desatualizados (achado 3): teste de `inUse` confirmado, e a verificação da exceção passa a valer só com as flags corrigidas.
- `GetModel(NULL, ...)` não zerava `*out` (achado 4). Agora zera antes do teste.
- Fecho do comentário e da seção 2 reescrito (achado 5).

### Rodada 8 (subagente Opus)

- Sem defeito de código. As flags `/EHs /EHc-` valem para o alvo inteiro, como esperado. Mutações do caso 10 (sem `inUse`, sem a saída do par ao fim da tradução) passam a falhar.
- Textos: a seção 1 e o cabeçalho do CMake descrevem as flags do núcleo como iguais às do motor, mais `/EHs /EHc-`. Typo "o mesma receita" corrigido.

### Rodada 9 (subagente Opus)

- `Translate` com `count == 0` devolvia 0 antes de conferir o handle, mas o cabeçalho promete código 1 para handle solto (achado 1). Agora a busca do handle acontece antes do atalho de `count == 0`.

### Rodada 10 (subagente Opus)

- Sem defeito de código. A mudança da rodada 9 não tinha teste (achado 1). Agora o caso 4 confere `Translate` com `count == 0` e handle vivo (devolve 0), e o caso 7 confere handle solto com `count == 0` (devolve 1). Total: 40.
- O DESIGN contradizia a seção 10 em quatro trechos sobre o DAT e as fases (achado 2). Corrigidos. O PLANO ainda listava a página do Nexus como pendência aberta; agora consta como resolvida em 25/12.

### Rodada 11 (subagente Opus)

- Sem defeito de código. Seis achados, todos em DESIGN.md e PLANO.md: página do Nexus marcada como opcional; pacote do núcleo descrito só para as 11 línguas já publicadas; fases F1 a F3 fora de ordem em relação ao PLANO; Etapa 1 do PLANO descrevendo roteamento que a v1 não tem, e nomes de função errados; nota de correção já cumprida; negrito de rótulo em item de lista no PLANO. Todos corrigidos.

### Rodada 12 (subagente Opus)

- Sem defeito de código. Quatro achados nos documentos, todos corrigidos: mod leve sem núcleo compatível agora não traduz (DESIGN, seções 4 e 6); F2 não tira a detecção antes da API ter `Route` e `Detect` (DESIGN, seção 9; PLANO, Etapa 2); a licença do núcleo entra na Etapa 3 como espera; só a troca do `-r8` saiu da Etapa 0 (a definição do identificador continua nela), porque a Etapa 0 não muda mod.

### Rodada 13 (subagente Opus, só documentos)

- Sem defeito de código. Oito achados de documento, todos corrigidos: README (DAT por último; descrição de `golden/` e `tools/`); PLANO (identificador de regras e troca do `-r8`; zips do PAT, já conferidos em `releases/1.2.0`, 11 em `upload-pl`; islandês só na sua origem; teste de exibição sem frase de dúvida; paralelismo negativo; revisão do zh_hant antes de publicar); ROTEIRO-ONDAS com nota de que o PLANO prevalece.

### Rodada 14 (subagente Opus, só documentos)

- Sem defeito de código. Três achados de texto, com quatro correções: README dava a Etapa 1 como concluída (agora "em andamento", com o que falta); PLANO separa Feito e Falta na Etapa 1; README diz que só MAT, PAT e SMAT têm cópia do motor (o DAT usa outro); PLANO Etapa 2 item 4 mantém o polonês como publicado.

### Rodada 15 (subagente Opus, só documentos)

- Sem defeito de código. Três achados de texto, corrigidos: o teste de carga e de memória com a DLL final entra em Falta do PLANO e no README; a seção 4 diz onde está o que falta; a contagem da rodada 14 passa a bater com a lista.

### Rodada 16 (subagente Opus)

- Sem achados.

### Revisão dos testes desta data (subagente Opus)

- Onze achados, corrigidos: memória medida com quatro pares e não três (agora 999 MiB com três, 1.329 MiB com quatro); script aceitava arquivo vazio e fonte inexistente como aprovados (agora código 2); saída do script em cp1252 quebrava com caractere fora da fonte (corrigido); conclusões mais fortes que a evidência (cobertura só das 8 frases, Arial sem cobrir marathi nem chinês, subset que não pode sair dos testes); fontes de terceiros listadas corretamente; lacunas de golden e de X-en nas línguas novas incluídas em `docs/TESTES.md`.

## 4. Pendências

Esta seção lista pendências do código e dos testes já feitos. O que falta para fechar a Etapa 1 está em PLANO.md, Etapa 1 (Falta), islandês e licença foram decididos em 25/12 (PLANO.md, tabela de decisões).

### 4.1. Trava do motor (decisão sua)

O motor (`mcmat_translator.cpp`, `apiMutex`) segura a trava durante `mcmat_load`, `mcmat_translate` e `mcmat_unload`. Por isso:
- um pedido de carga de outro par espera a tradução em andamento;
- medido: um lote de 600 frases em en-pt levou o pedido de en-ar a esperar cerca de 7,7 s; a carga de en-ur sozinha leva 109 ms.

Opções:
- a) mudar o motor para que a trava seja por modelo. Exige provar que o Marian e o bergamot aguentam duas instâncias em threads diferentes. Não foi testado.
- b) manter a trava e pedir lotes pequenos aos mods. Só o tempo de cada chamada muda.
- c) carregar em um thread dedicado do núcleo. Só resolve se a carga não precisar do `apiMutex`, o que hoje não é o caso.

Recomendação: (b) agora, com um teste de tempo antes de decidir (a).

Decisão (25/12, tomada pelo projeto): (b). O motor não muda nesta etapa. Os mods (Etapa 2) pedem lotes pequenos, e o tamanho do lote sai de uma medida de tempo feita na Etapa 2. A opção (a) só volta se a medida mostrar espera inaceitável com lotes pequenos. Nenhuma medida de (a) foi feita.

### 4.2. Outras pendências

- Pasta do PCRE2. O configure cria `translator/extern/pcre2/CMakeLists.txt` dentro do repositório do MCM. A pasta é ignorada pelo Git. Corrigir com `FETCHCONTENT_SOURCE_DIR_PCRE2` numa rodada seguinte.
- Caracteres e pastas do disco. Acento, junção, link, nome 8.3 e caixa diferenciada não foram testados em disco. A chave pode duplicar em volume com caixa diferenciada ligada. Pode duplicar também quando o mesmo caminho é acessado de outra forma: caminho local e compartilhamento (`\\localhost\C$`), ou nome de servidor e IP.
- Volume sem letra. `GetFinalPathNameByHandleW` pode falhar nesse tipo de volume. Não há caminho alternativo.
- Chinês tradicional. "Dragonborn" saiu "龍之初" (literalmente "início do dragão"). Precisa de revisão de tradução antes de publicar (PLANO.md, Etapa 3). A regra do autor sem falante nativo vale aqui: a revisão é feita aqui, e só um falante que se oferecer a revisar muda isso.
- Detecção de língua e roteamento. A v1 não confere a língua de origem. Um par `ar-en` com alemão de entrada sai sem tradução. Quem escolhe o par é o chamador.
- Shortlist não usada. O MCM roda com `--no-shortlist`, e a v1 faz o mesmo. `lex.bin` do PAT e do DAT não entra nesta versão.
- Tempo de carga. Medido agora: 0,12 a 0,13 s por `GetModel`, com o arquivo já no cache do disco. Medida a frio não foi feita.
- Memória por número de pares: medida feita (`docs/TESTES.md`). Com a DLL final, cerca de 330 MiB por par em memória privada, e 999 MiB com três pares. Falta a medida no jogo, com o consumidor (nível 9).
- Teste no jogo para escrita em árabe, urdu, marathi e fonte de chinês tradicional.

## 5. Como rodar

```
cmake -S native -B native/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DMCMAT_ENGINE_DIR="C:/Claude/Diogo/Skyrim/Mods/MCMAutoTranslator-github/translator"
cmake --build native/build --target TranslationCore test_core tc_translate
native/build/test_core.exe <pasta en-pt> golden/input_en.txt golden/output_en-pt.txt models/ar-en models/en-ar models/ur-en
native/build/tc_translate.exe models/en-ar golden/smoke_en.txt
```

A pasta `en-pt` não está em `models/` deste repositório. Ela vem do MCM (`MCMAutoTranslator-github/models/en-pt`).
