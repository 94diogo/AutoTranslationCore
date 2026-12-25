# Transição em ondas: primeiro as línguas em desenvolvimento

> Nota de 25/12/2026: as ondas abaixo são anteriores ao [PLANO.md](PLANO.md). Onde houver diferença (roteamento e detecção na Onda 0, início pelo SMAT), vale o PLANO.md.

Análise de 25/12/2026. Complementa [DESIGN.md](DESIGN.md) e [ANALISE-IMPACTO.md](ANALISE-IMPACTO.md). Nada foi publicado nem alterado nos mods.

## 1. Línguas em desenvolvimento (das páginas Nexus)

A lista mais completa está na página do DAT:

| Idioma | Código | Modelo (registro Mozilla, 25/12) | Qualidade do modelo |
| --- | --- | --- | --- |
| Árabe | ar | ar-en e en-ar, `base-memory` | boa (mesma família dos atuais) |
| Urdu | ur | ur-en e en-ur, `base-memory` | boa |
| Marathi | mr | mr-en e en-mr, `base-memory` | boa |
| Chinês tradicional | zh_hant | zh_hant-en e en-zh_hant, `base-memory` | boa |
| Islandês | is | is-en e en-is, `base-memory` | boa, mas ver ressalva |
| Vietnamita | vi | en-vi `base-memory`; vi-en `tiny` | mista |
| Bengali | bn | bn-en e en-bn, `tiny` | menor |
| Hindi | hi | hi-en e en-hi, `tiny` | menor |
| Indonésio | id | id-en e en-id, `tiny` | menor |
| Turco | tr | tr-en e en-tr, `tiny` | menor |

Ficção (élfico, valiriano) está na lista, mas não tem modelo. Fica fora.

Divergências entre as páginas:
- MAT e PAT: as páginas ao vivo no Nexus (conferidas em 25/12) já listam polonês em "Languages", não em desenvolvimento. Só os rascunhos locais (`nexus/description.bbcode`) ainda têm polonês na lista de desenvolvimento. O polonês do PAT está publicado (arquivo de 24/12).
- MAT e PAT não listam turco nem chinês tradicional. Só o DAT lista.
- SMAT não tem lista de línguas em desenvolvimento.

Ressalvas:
- Islandês: decidido em 25/12, Etapa 4, depois do vietnamita. O registro de 25/12 diz "Release" (base-memory nos dois sentidos). Um comentário da comunidade diz que saiu do build do Firefox; não foi conferido daqui. O teste de qualidade vem antes de publicar.
- Os modelos `tiny` são de qualidade menor que os `base-memory` que os mods usam hoje. Bengali, hindi, indonésio e turco precisam de teste de tradução antes de publicar.

## 2. O que a estratégia de ondas resolve

A ideia de começar pelas línguas novas está certa. Ela evita reenviar os 11 pacotes atuais e não mexe em nada publicado. Os pacotes atuais continuam funcionando sem mudança.

## 3. O que os números mostram

As duas primeiras linhas da tabela são medidas de PT-BR (ANALISE-IMPACTO.md). A linha do núcleo de árabe tem o disco medido nas pastas de modelos; o download é estimativa, com a proporção de 0,71 a 0,73 (zips do MAT entre 0,71 e 0,73; núcleo PT-BR 0,695). A linha das 19 origens é estimativa.

| Cenário | Descompactado | Para baixar | Situação |
| --- | --- | --- | --- |
| MAT 1.7.0, PT-BR (medido) | 393,9 MB (disco) | 281,4 MB | referência, ANALISE-IMPACTO.md |
| Núcleo PT-BR, união dos modelos dos quatro mods (medido) | 475,3 MB (disco) | 330,3 MB | ANALISE-IMPACTO.md, com lex.bin |
| Núcleo de árabe: 9 origens atuais sem lex.bin (386,4 MB), pares en-ar e ar-en (66,6 MB), DLL (6,3 MB) | cerca de 459 MB (disco medido nas pastas) | 336 MB (zip montado e medido, deflate nível 9; não é o zip do Nexus) | medido |
| Núcleo de língua nova, lendo as 19 origens | cerca de 700 MB (estimativa) | cerca de 510 MB (estimativa, com a razão medida de 0,733) | faltam 6 pares; tamanhos do models.json |

O par ar-en entra no núcleo de árabe porque o PAT lê texto já escrito na língua de destino (o zip PT-BR do PAT já traz pt-en). A regra de origem igual ao destino vale para MAT, SMAT e DAT (ANALISE-FOMOD-ORIGENS.md, ponto 3).

As estimativas não foram medidas em zip; antes de fechar o tamanho, medir o zip pronto.

Consequências:

1. A primeira língua nova pesa 336 MB para baixar, com as origens atuais (zip montado e medido). Um pacote PT-BR de hoje pesa 281 a 327 MB.
2. Migrar PT-BR não reduz nada enquanto a regra valer. Ao adicionar as 10 línguas novas como fontes, o PT-BR sobe de 281 para cerca de 470 a 490 MB (estimativa). A economia só aparece com dois ou mais mods (ANALISE-IMPACTO.md, seção 3).
3. Os pacotes antigos não leem idiomas novos. São 11 arquivos fechados. Para ler árabe, um mod precisa da versão nova que aceita o núcleo. Sem isso, texto em árabe em um MCM de PT-BR fica sem tradução.

## 4. Proposta de ondas

**Onda 0: núcleo v1 (sem mexer em mod publicado).**
- Engine (Bergamot), roteamento e detecção no núcleo.
- Pares das línguas novas escolhidas, com as 19 línguas de origem (decidido em PLANO.md).
- Golden set com textos de MCM, SMAT, PAT e DAT para cada língua nova.
- Começar pelo SMAT (quem pediu o núcleo está lá; memória de 22/12).

**Onda 1: quatro mods com suporte ao núcleo (uma versão de cada).**
- Os mods leem o idioma do núcleo, não de um INI por língua. Assim cada mod vira um arquivo só, para qualquer idioma.
- Pacotes atuais (11 por mod) não mudam. Continuam funcionando, mas não leem idiomas novos.
- Na página, a versão nova aparece como "versão leve, precisa do núcleo do seu idioma". Quem já tem o pacote antigo pode continuar com ele.

**Onda 2: primeira língua nova publicada.**
- Ordem sugerida, pela qualidade do modelo: árabe, urdu, marathi e chinês tradicional (todos `base-memory` nos dois sentidos). Depois vietnamita e islandês. Por último bengali, hindi, indonésio e turco, depois de teste de qualidade.
- Por língua: um núcleo (zip) e os 4 mods leves já publicados. Na página do Nexus, 4 arquivos de mod para todos os idiomas novos, mais 1 núcleo por idioma.

**Onda 3 em diante: migrar as línguas atuais, uma de cada vez.**
- Migrar PT-BR, por exemplo, exige que o núcleo de PT-BR exista e que o pacote antigo seja substituído pela versão leve.
- Pacote antigo fica disponível durante toda a migração, com a nota de que não lê as línguas novas.

## 5. Decisões para o autor

Decididos (PLANO.md, tabela de decisões):

- Política de fontes: ler as 19 línguas (cerca de 510 MB para baixar, estimativa).
- Primeiras línguas: árabe, urdu, marathi e chinês tradicional.
- Polonês: só destino, PAT 1.2.0 já publicado com ele.
- Transição: pacotes publicados ficam no ar até cada língua ser migrada.

Ainda aberto:

- Islandês: decidido em 25/12 (Etapa 4). Antes de publicar a língua, teste de qualidade e conferência do build do Firefox.
- Licença do código do núcleo: decidida em 25/12 (MPL 2.0, arquivo LICENSE). Não trava mais a Etapa 3.
