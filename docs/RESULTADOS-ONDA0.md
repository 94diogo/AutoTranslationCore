# Onda 0 (MAT): resultados de medição e teste

Data: 25/12/2026. Feito pela sessão do MAT. Nada foi commitado, publicado, nem alterado na página do Nexus, nem em outro mod. Os testes rodaram só com uma cópia do motor em `scratchpad\onda0\engine`, nunca na pasta `Data` do jogo.

## 1. Golden set (engine, PT-BR)

Arquivos (nesta pasta, `golden\`):
- `input_en.txt`: 42 textos em inglês, únicos, na ordem de origem.
- `output_en-pt.txt`: saída do motor PT-BR entregue hoje (mcmat_translator 1.0.1, o mesmo arquivo do zip 1.7.0 PT-BR, que não mudou na 1.8.1).
- `MANIFESTO-SHA256.txt`: hashes da entrada, da saída, da DLL, do `model.bin` e do `mcmat_cli.exe`.

Como foi gerado: `mcmat_cli --no-shortlist --batch 48 models\en-pt < input_en.txt`. `--no-shortlist` é o que o MAT usa (`Engine.cpp:138`). `--batch 48` é o tamanho de lote do worker (`Worker.cpp:21`).

Limitações, que precisam ser resolvidas antes de dizer que o golden é "o do MAT":
- **Não é a lista do perfil Default.** Essa lista não está neste PC nem no repositório. Os 42 textos são: os 20 de `translator\tests\mcm20_en.txt` e 22 textos em inglês da coluna de origem do cache do perfil de teste (`cache_pl.tsv`). A lista do Default precisa ser refeita com os arquivos do perfil Default, ou a partir do log dele.
- **É a saída do motor, não a do MAT.** O MAT aplica antes e depois do motor: lista de palavras de rótulos de uma palavra (ex.: "General" continua "General" no motor, e o MAT resolve pela lista), correções do usuário, regras de idioma e cache. Um golden do MAT inteiro exige rodar o pipeline completo, o que hoje só acontece no jogo.
- Amostra pequena (42 linhas, 178 palavras). Serve para pegar mudança de motor, não para medir qualidade.

## 2. Teste de carga única (mesmo caminho do DLL)

Script: `test_load.py` (modos `same` e `procs`). Medido com `K32GetProcessMemoryInfo` (private = memória privada confirmada).

**Mesmo processo, mesmo caminho (é o que acontece no SKSE, onde todos os mods rodam):**

| Passo | Working set | Private |
| --- | --- | --- |
| início | 16,9 MB | 10,1 MB |
| DLL carregada pelo 1º mod | 18,1 MB | 10,4 MB |
| DLL carregada pelo 2º mod | 18,1 MB | 10,4 MB |
| 1º modelo en-pt (`mcmat_load`) | 106,5 MB | 341,3 MB |
| 2º modelo en-pt (mesma DLL) | 191,1 MB | 670,2 MB |
| descarregar os dois | 21,4 MB | 13,7 MB |

- **Mesmo módulo:** sim. Os dois `WinDLL` têm o mesmo handle (`0x7ff9d4b60000`), e `GetModuleHandle` devolve o mesmo.
- **Contador de referência:** um `FreeLibrary` deixou a DLL carregada, porque o outro handle ainda a segura.
- **Modelos:** **não são compartilhados.** Cada `mcmat_load` cria um modelo novo. O 2º en-pt custou +329 MB de memória privada. A DLL compartilhada economiza só o código (poucos MB).

**Dois processos ao mesmo tempo, mesmo caminho:**

| Processo | Private após carregar en-pt |
| --- | --- |
| A | 342,2 MB |
| B | 341,9 MB |

Entre processos, a memória dos modelos é duplicada. O Windows compartilha só as páginas de código. Então a hipótese de DESIGN.md seção 5 ("um núcleo, uma cópia na memória") vale só para o código, não para os modelos.

**Consequência para o desenho:** para economizar memória de verdade, o núcleo precisa ter um cache de modelos dentro do processo, com contagem por par (`TC_GetModel(par)` + `TC_ReleaseModel`). Sem isso, cada mod que chama `mcmat_load` paga o modelo de novo. Isso precisa entrar no desenho antes da extração (item 4).

## 3. Fingerprint de regras: onde está e o que muda

Onde hoje:
- `native\src\Worker.cpp:188`: `const auto fingerprint = scan::Fingerprint(g_dataDir) + "-r8";`. O sufixo `-r8` é escrito à mão, a cada mudança de leitura. O comentário diz: "the suffix changes when the reading itself changes".
- `native\src\Worker.cpp:189`: compara com `store::ScanFingerprint()`. Se for igual, pula a leitura dos mods ("nothing changed since the last one").
- `native\src\Store.cpp:277` e `:370`: a impressão digital é guardada na primeira linha do cache, `#MCMAT1 fingerprint=<hash>-r8`.
- As linhas do cache são `origem<TAB>tradução` (`cache_pl.tsv`). **Nenhuma linha tem versão de regra.**

O que isso quer dizer, verificado:
- Trocar `-r8` por `-r9` força a releitura dos mods. Não há sinal de que apague as traduções que já estão no cache. Eu não rastreei todo o `Store.cpp` para confirmar se elas são refeitas, então isso fica como pendência de leitura.
- Mudanças de regra de idioma (`Text.cpp`, `PickModel` e `PickFromEnglish`, por exemplo) mudam a saída do motor de roteamento, mas não mudam a chave de cache. A única marca é o `-rN`, e ele é manual.

O que mudaria se o fingerprint viesse do núcleo:
- `Worker.cpp:188` passa a usar `TC_Version().rules` (versão das regras do núcleo), no lugar do `-r8` fixo. Cada mod deixa de ter o próprio número.
- `Store.cpp:370` grava o fingerprint do núcleo no cabeçalho. Um cache antigo de outro mod fica com outro cabeçalho, e isso vira o aviso de "regra mudou".
- Regras de idioma (`Text.cpp`) saem do mod e entram no núcleo. O MAT só chama `TC_Route` e `TC_Detect`.

## 4. Extração do motor (item 4): não feita nesta onda

Motivo, com a regra do pedido ("só depois do item 1 estar pronto para comparar"):
1. O golden set é pequeno e não é o do Default (seção 1). Sem o golden do MAT completo, não há como provar "nenhuma saída muda".
2. O desenho ainda tem decisões em aberto (DESIGN.md seção 10): núcleo opcional ou obrigatório, nome, e se o DAT entra. Extrair agora fixaria a API antes da decisão.
3. O cache de modelos por par (seção 2) muda a API. Melhor decidir antes de versionar a `TC_GetApi`.

O que já existe e ajuda na extração: `translator\src\mcmat_translator.h` já é uma API C separada (`mcmat_load`, `mcmat_translate`, `mcmat_free`, `mcmat_unload`, `mcmat_version`), sem SKSE e sem thread própria. A extração é principalmente renomear, versionar e acrescentar o cache de modelos. Não toquei em nada disso.

## 5. Perguntas para o Diogo

1. Liberar a lista do perfil Default para o golden set (ou o caminho dos arquivos de MCM dele). Sem isso, o golden é um substituto.
2. Confirmar que o cache de modelos por par (contagem de referência dentro do processo) entra no núcleo. Sem ele, o ganho de memória do item 2 não existe.
3. Decidir opcional ou obrigatório (DESIGN.md, seção 10, pergunta 1). A API muda conforme a resposta.
4. Autorizar a leitura completa do `Store.cpp` para confirmar se traduções antigas são refeitas quando `-rN` muda.

## 5b. Respostas do Diogo (recebidas pela sessão do motor universal)

1. Lista do Default: não existe mais perfil Default. O golden set atual (seção 1) fica como referência.
2. Cache de modelos por par no núcleo: sim, mas só para as línguas novas ainda em desenvolvimento. Para as já publicadas (MAT incluso), nada muda agora.
3. Resposta "sim" sobre Store.cpp ou extração do motor: ambígua. Não tratar como confirmada. Nenhum dos dois foi feito.

## 6. Arquivos

- `onda0\build_golden_inputs.py`: monta a entrada.
- `onda0\test_load.py`: teste de carga (modos `same` e `procs`).
- `onda0\golden\`: entrada, saída, manifesto SHA-256 e a saída de erro do CLI.
- Motor usado (não copiado para cá, por tamanho): `scratchpad\onda0\engine\` (DLL 6,3 MB e `model.bin` 31,6 MB, extraídos do zip 1.7.0 PT-BR).
