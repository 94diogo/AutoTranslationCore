# Plano de testes do núcleo

Revisto em 25/12/2026, depois das rodadas de revisão 1 a 16 e da revisão dos testes desta data. Atualiza o item 6 e o item 7 da Etapa 1 do PLANO.md. Os números vêm de execuções desta data.

## Níveis

| Nível | O que prova | Como roda | Estado |
| --- | --- | --- | --- |
| 1. Programa (API e cache) | Handles, limite de 3 pares, LRU, falhas, uso durante tradução, caminhos | `native/build/test_core.exe` com 6 argumentos (RESULTADOS-ETAPA1.md, seção 5) | Feito: 40 de 40, saída 0 |
| 2. Compatibilidade (golden) | Saída do motor igual à referência | `tools/teste_golden_novas.py <tc_translate.exe>` (en-X, 42 linhas, referência gerada pelo motor) e o `test_core` (en-pt, 42 de 42) | Feito para as quatro línguas novas (regressão) e para en-pt. Revisão da qualidade: pendente (nível 7)
| 3. Pares novos, saída | Os quatro pares carregam e produzem saída nos dois sentidos | `tc_translate` com `golden/input_en.txt` (en-X) e a saída em X-en (ida e volta) | Feito: 42 linhas em cada sentido, sem linha vazia; determinismo conferido. Ida e volta medida (ver abaixo)
| 4. Falhas injetadas | Nenhum estado preso quando uma alocação ou o motor falha | Motor falso com `/EHs /EHc-` (rodada 7) | Feito, fora do repositório (scratchpad). Não está no `tools/` |
| 5. Cobertura de fontes | As fontes cobrem os caracteres das saídas de teste | `python tools/teste_cobertura_fontes.py <saídas> -- <fontes>` | Feito para as 8 frases de smoke e para as 42 linhas do golden (ver abaixo) |
| 6. Memória | Consumo do núcleo por número de pares em uso | Medida fora do repositório, com a DLL final (ver abaixo) | Feito |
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

## Riscos e próximos passos, em ordem

1. Nível 7 para as línguas novas: pedir ao autor só os textos reais na própria língua (a revisão da tradução continua aqui, sem falante nativo) e revisar antes da Etapa 3, para comparar as saídas X-en com uma referência revisada.
2. Nível 8 (jogo), com o autor presente: livro de teste de cada língua com a receita de fontes da memória (fontlib + DSD). Começa pelo árabe.
3. Nível 9: quando o MCM migrar, repetir os níveis 1 a 3 com a DLL carregada pelo SKSE.
