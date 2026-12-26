# Instruções para a sessão do MCM Auto Translator (MAT)

Escrito pela sessão do núcleo (25/12). Vale para a Etapa 2 (MAT chama o núcleo) e para a criação de pacotes de idioma novo. Quem faz o pacote de cada idioma é a sessão do MAT. A sessão do núcleo só recebe o resultado pronto.

Antes de agir, leia: [PLANO.md](PLANO.md) (Etapa 1 e 2), [DESIGN.md](DESIGN.md) (seção 3, API), [ROTEIRO-ONDAS.md](ROTEIRO-ONDAS.md) e [ANALISE-FOMOD-ORIGENS.md](ANALISE-FOMOD-ORIGENS.md).

## 1. O que é o núcleo

- Repo: `<pasta Mods>\AutoTranslationCore` (GitHub `94diogo/AutoTranslationCore`).
- DLL: `native/build/TranslationCore.dll`. Cabeçalho da API: `native/include/TranslationCore.h`.
- API v1: `TC_GetApi(1)` devolve a tabela `TcApi1`: `Version`, `GetModel`, `ReleaseModel`, `Translate`, `Free`, `LoadedCount`, `Loaded`. A tabela de uma versão publicada não muda. Função nova vai em `TC_GetApi(2)`.
- Caminho fixo para os mods: `Data\SKSE\Plugins\TranslationCore\TranslationCore.dll`.
- Modelos: `Data\SKSE\Plugins\TranslationCore\models\<par>\` com `model.bin`, `vocab.src.spm`, `vocab.trg.spm` e `manifest.json`. Sem `lex.bin` (o MCM usa `--no-shortlist`).
- Textos e caminhos em UTF-8.
- Erros de `GetModel` e `Translate`: 0 ok; 1 argumento inválido, pasta inexistente ou handle já solto; 2 par sem arquivo ou falha ao carregar; 3 modelo com falha e ainda em uso (soltar as referências e pedir de novo); 9 exceção interna (texto em `err`); 100+r erro do motor.
- Revisão de 26/12: o cabeçalho da API agora descreve o comportamento de UTF-8 inválido, de vocabulário trocado, de `inputs[i]` NULL (101) e de espera do `apiMutex` em `GetModel`/`ReleaseModel`. Leia essa parte antes de chamar a API da thread principal do jogo. A DLL corrigida recusa modelo com cabeçalho alterado (tabela inconsistente) com código 2; antes travava o processo. Limite conhecido: um arquivo alterado de propósito pode ainda derrubar o processo (a forma de cada tensor não é conferida contra o dataLength; também não se confere o campo type, o alinhamento dos dados nem o NUL do nome). A proteção real é o SHA-256 do manifest, conferido no pacote. A ABI da v1 não mudou.
- Cada `GetModel` dá um handle. Cada handle precisa de um `ReleaseModel`. Cache de 3 pares, LRU; par com handle em uso nunca sai.
- `Translate` é bloqueante e usa um núcleo de CPU. Devolve `outputs[i]` que precisa de `Free`. Em falha, todos os `outputs` ficam NULL.

## 2. Ligar o MAT ao núcleo (Etapa 2)

1. Trocar a chamada ao `mcmat_translator.dll` pela tabela `TC_GetApi(1)`. Carregar a DLL do núcleo pelo caminho fixo acima, e não copiar a DLL para dentro da pasta do MAT.
2. Conferir `Version()` na inicialização e registrar o resultado no log.
3. Pasta do par: `models\<origem>-<destino>` ou `models\<origem>-en` etc. Usar `GetModel` por par e guardar o handle enquanto houver uso. Soltar com `ReleaseModel`.
4. Erro 3: soltar as referências e pedir de novo. Erro 1 ou 2: o texto fica sem tradução, o aviso vai para o log, e o jogo segue.
5. Lotes: medir o tamanho de lote na Etapa 2 (a chamada `Translate` segura o `apiMutex`, então lote grande trava as outras threads). Não fixar número sem medida.
6. Não mudar o comportamento de cache, de detecção de idioma e de texto do MAT nesta etapa. O objetivo é só trocar o motor, com a saída igual ao golden set do MAT.

Teste da troca: golden set do MAT (en-pt, 42 linhas, saída igual) e teste no jogo com CONTINUAR, perfil e console conforme as memórias do projeto.

## 3. Criar um idioma novo (pacote)

Um pacote por idioma de destino, com os pares do destino e de todas as origens da v1.

**a) Baixar os modelos do registro da Mozilla.**
- Registro: `https://storage.googleapis.com/moz-fx-translations-data--303e-prod-translations-data/db/models.json`.
- Para cada par, escolher a variante que o Firefox usa: `Release Desktop`, se houver; senão `Release`; entre duas `Release`, `base-memory`.
- Baixar com `translator/tools/fetch_models.py` do MCM (é o mesmo que gerou os pares atuais). Conferir cada arquivo com o `uncompressedHash` do registro.
- Pares do destino: `en-<destino>` e `<destino>-en`. Pares de origem: `<origem>-en` para cada origem da v1.

**b) Conferir os pares de origem.**
- Cada origem nova precisa de um par `X-en` pronto e de um golden: `golden/origens-novas/input_<par>.txt` (frases curtas) e `output_<par>.txt` (saída do motor). Rodar `tools/teste_origens_novas.py` depois de atualizar a lista `PARES`.
- Se o `X-en` não existir ou não passar, a origem não entra no FOMOD da v1 (PLANO, Etapa 1, item 4).

**c) Montar o pacote.**
- Script: `tools/gera_pacote_nucleo.py <destino> --saida releases\<destino> --versao 0.1.0`.
- Ele usa a lista `ORIGENS` do próprio script. Ao incluir um idioma novo, adicionar o código e o nome em `ORIGENS` (e nele entra como origem de todos os outros pacotes).
- Saída: um zip com `SKSE\Plugins\TranslationCore\` (DLL, LICENSE, THIRD-PARTY.txt com os avisos das bibliotecas do motor, `models\SOURCES.md`, pares) e `fomod\` (ModuleConfig e info). Sem `lex.bin`.
- Inglês fica sempre instalado (é o pivô). Cada origem é uma caixa, marcada por padrão.
- Islandês fica fora da v1 (PLANO, Etapa 4).
- Polonês é só destino, não origem (decisão do autor, memória do projeto).

**d) Testar o pacote, nesta ordem.** Os scripts estão em `tools/`, e o último passo é manual:
1. `python tools/teste_pacote_nucleo.py <zip> native\build\tc_translate.exe --extrair <pasta vazia>`: XML, caminhos do FOMOD, sem `lex.bin`, SHA-256 de cada modelo dentro do zip; extrai e traduz com o par `ar-en` .
2. `python tools/simula_fomod.py <zip>`: instalação simulada com três seleções (padrão, nenhuma origem, só ja e ko).
3. Traduzir com cada par extraído (cada `X-en` contra o golden; cada `en-X` só com saída não vazia). Hoje feito por um script de uma linha; se virar rotina, incluir em `tools/`.

Resultado conhecido com os pacotes de 26/12 (ar, ur, mr, zh_hant, DLL corrigida): 19 pares, 17 origens, 76 pares traduzindo, simulação OK. Tamanhos: ar 489.112.227 bytes, ur 488.876.564, mr 489.217.299, zh_hant 499.662.641. Esses zips estão em `releases\` deste repo; os de 25/12 foram substituídos, então recebam os de 26/12.

**e) Registrar.** Adicionar uma seção em `docs/TESTES.md` com a tabela do pacote novo (tamanho, testes, resultado) e atualizar a lista de origens em `docs/PLANO.md`.

## 4. Regras que valem nesta sessão

- Não commitar, não dar push e não publicar no Nexus sem pedido do autor. Publicação passa pela sessão "Nexus (Texto e Arte)", depois do ok do autor.
- Tradução de modelo `tiny` (vietnamita, bengali, hindi, indonésio, turco) precisa de teste de qualidade antes de publicar. A referência é gerada pelo motor, sem revisão humana.
- Teste no jogo: perfil de teste `MmXJHs_Hg`, conferido no `vortex.log` no mesmo comando que abre o jogo. Entrar só por CONTINUAR. Comandos de console com FormID de 8 dígitos conferidos no Skyrim.esm. `qqq` para sair sem salvar. Nunca Salvar no MCM.
- Não instalar o pacote no Vortex sem ok do autor (muda o estado do Vortex e a pasta do jogo).
- Quando um pacote estiver pronto e testado, mandar para a sessão do núcleo: caminho do zip, tabela de testes e o que ficou sem teste. Não mandar código-fonte da DLL nem modelo solto.
