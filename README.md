# Auto Translation Core

Motor de tradução compartilhado para os mods de tradução do Skyrim Special Edition:

- MCM Auto Translator (MAT)
- Plugin Auto Translator (PAT)
- SKSE Menu Auto Translator (SMAT)
- Dialogue Auto Translator (DAT), entra por último (Etapa 4)

Hoje MAT, PAT e SMAT carregam cada um a própria cópia do motor e dos modelos. O DAT usa outro motor. Este repositório reúne o motor em um só lugar. Cada mod continua sendo um pacote próprio, com a sua função.

**Estado:** Etapa 1 em andamento. A DLL do núcleo (API v1 e cache de modelos) está compilada e testada localmente. Os pares das origens e o FOMOD estão prontos e testados. Faltam a revisão de qualidade das línguas novas (modelos pequenos), o teste no caminho do MO2 e a publicação. Nada foi publicado, e nenhum mod depende deste repositório ainda.

## Onde começar

- [docs/PLANO.md](docs/PLANO.md): passo a passo do projeto, quem faz cada parte e como cada etapa é revisada.
- [docs/TESTES.md](docs/TESTES.md): plano de testes, o que está feito e o que falta.
- [docs/RESULTADOS-ETAPA1.md](docs/RESULTADOS-ETAPA1.md): resultados e revisões da Etapa 1.
- [docs/DESIGN.md](docs/DESIGN.md): desenho técnico (o que entra no núcleo, API, cache, fases).
- [docs/ROTEIRO-ONDAS.md](docs/ROTEIRO-ONDAS.md): ordem das línguas e das versões dos mods (ondas 0 a 3).
- [docs/ANALISE-IMPACTO.md](docs/ANALISE-IMPACTO.md): medidas de tamanho e espaço em disco, com e sem o núcleo.
- [docs/ANALISE-FOMOD-ORIGENS.md](docs/ANALISE-FOMOD-ORIGENS.md): escolha de idiomas de origem no instalador.
- [docs/IDEIA.md](docs/IDEIA.md): a ideia original (comentário no SMAT, 21/12/2026).

## Estrutura

| Pasta | Conteúdo |
| --- | --- |
| `docs/` | Desenho, planos e análises. |
| `native/` | Código do núcleo (DLL `TranslationCore.dll`, API v1), testes e CMake. |
| `tools/` | Scripts de medição, geração dos textos de teste e testes (golden das línguas novas, origens novas, corrupção, pacote, FOMOD e cobertura de fontes). Ver `docs/TESTES.md`. |
| `golden/` | Textos de teste e a saída esperada: en-pt com referência de teste; en-ar, en-ur, en-mr e en-zh_hant como regressão (gerada pelo motor, não revisada); ida e volta X-en. |
| `models/` | Modelos locais para teste. Não vai para o Git (ignorado). |
| `releases/` | Pacotes gerados. Não vai para o Git (ignorado). |
| `licenses/` | Avisos de licença das bibliotecas que a DLL usa (`THIRD-PARTY.txt`). Vai para dentro do pacote. |
| `nexus/` | Texto da página do Nexus (rascunho, não publicado). |

## Línguas

Onda 0: árabe (ar), urdu (ur), marathi (mr) e chinês tradicional (zh_hant). Depois vêm as outras línguas em desenvolvimento e, por último, a migração das línguas já publicadas. A ordem completa está em [docs/ROTEIRO-ONDAS.md](docs/ROTEIRO-ONDAS.md).

## Licença

Os modelos vêm do projeto Firefox Translations (Mozilla), sob MPL 2.0. O código do núcleo deste repositório está sob MPL 2.0 (arquivo `LICENSE`), a mesma licença do motor Bergamot que ele usa. Licença escolhida pelo projeto em 25/12.
