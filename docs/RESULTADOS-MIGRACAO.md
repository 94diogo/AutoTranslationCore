# Resultados da migração (Core), 27/12

Escopo: pacotes do núcleo por idioma para o MAT de arquivo único. Nada publicado no Nexus.

## Status

| Item | Status | Evidência |
|---|---|---|
| F: pacotes 0.2.0 das 11 línguas antigas (pt, ru, ja, zh, es, ko, it, de, fr, en, pl) | feito localmente (zips fora do Git) | `releases/<código>/TranslationCore-<código>-0.2.0.zip` |
| T18 pacotes: `teste_pacote_nucleo.py` nos 11 antigos | OK em todos (XML, caminhos, sem lex.bin, 16 ou 15 pares com hashes, DLL igual à de native/build) | saída da sessão (scratchpad); repetir com `--extrair` para a tradução ar-en |
| T18 pacotes: `simula_fomod.py` nos 11 antigos | rodou; checar linha RESULTADO de cada um | idem |
| T18 pacotes: 8 novos (ar, ur, mr, zh_hant, hi, bn, vi, is) | feito na Etapa 3 (19 de 19 OK) | ver Etapa 3 |
| G: API v1 congelada | feito: nenhuma mudança em `native/include/TranslationCore.h` nesta etapa | `git diff` do branch |
| H: tamanho de lote do apiMutex | feito: 10 linhas por chamada (decisão D10 do MCM) | medição em `scratchpad/mede_lote.py` (1 linha 0.14 s; 10 linhas 0.21 s; 42 linhas 0.76 s; 200 linhas 1.97 s; lote 10 segura o mutex ~0.09 s) |
| Golden en-pt do núcleo | 40 de 43 iguais; 3 diferentes são as linhas de token (decisão D2) | Etapa 3 |
| T1 a T9, T10 a T17, T19 | pendentes (não rodados nesta sessão) | — |
| I: docs/PLANO.md | não atualizado nesta sessão | — |
| J: rascunho local da página do Core com todos os idiomas | pendente | — |
| K: mensagem à sessão do Core no início e no fim | início e meio enviados na Etapa 3; fim pendente | — |

## Decisões que dependem do autor

Versão 0.2.0 ou 0.1.x (a DLL é a mesma da 0.1.1); origens bn, hi, id e tr no FOMOD (D8; os pacotes 0.1.4 publicados já as incluem); licença MPL 2.0; revisão de qualidade de urdu, marathi e chinês tradicional; publicação (nada foi publicado).

## Limitações

Os testes de pacote não instalam nada no Vortex nem no MO2. Os textos do instalador nos 9 idiomas antigos e em en/pl não foram revisados por falante nativo (D9).
