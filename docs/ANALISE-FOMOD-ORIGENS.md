# FOMOD de idiomas de origem (motor TranslationCore): análise

Escrito pela sessão do MAT, a pedido da sessão do motor. As decisões de origem já estão no PLANO.md (tabela de decisões): aviso quando a origem detectada está desmarcada, e um conjunto só para MAT, PAT, SMAT e DAT. Nada alterado no MAT nem no DESIGN.md.

Correções do Diogo (25/12) já aplicadas aqui:
- A regra "todo pacote lê todas as línguas" não muda. O mod lê todas; a escolha do usuário é só quais dessas usar.
- O FOMOD é do motor (TranslationCore). A escolha vale para o motor e para MAT, PAT, SMAT e DAT.

Nota de base (25/12): as medidas de pastas abaixo estão em MiB (2^20), com `lex.bin`. Valores de zip e de registro são MB decimais, e aparecem marcados como tal. Para o núcleo, vale o [ROTEIRO-ONDAS.md](ROTEIRO-ONDAS.md) (sem `lex.bin`, razão 0,71 a 0,73).

## Medidas (pastas `models\` do MAT, bruto)

- Pares S-en comuns: 35 a 37 MB cada (de, es, fr, it, pt, ru).
- Pares CJK S-en: ja-en 68,4 MB, ko-en 67,7 MB, zh-en 68,1 MB.
- pl-en não está em `models\` do MAT. O registro da Mozilla, segundo a sessão do motor (db/models.json, 25/12), lista pl-en como Release (base-memory, 31,6 MB decimais). Conferido no models.json baixado em 25/12 (URL pública do registro): pl-en e en-pl, Release, base-memory, mesmo tamanho do modelo. Polonês só destino é decisão do autor, não falta de modelo.
- Pacote de destino X: S-en para as outras origens + en-X (pivô pelo inglês).
- Zips: os PT-BR em disco são 1.7.0, com 281,4 MB. O valor de 268 MB dos zips 1.8.1 (PT, DE) provavelmente é o mesmo zip de 281,4 MB decimais, que dá 268,4 MiB. Não foi conferido na 1.8.1. Só o polonês 1.8.1 foi medido, com 312,1 MB decimais.

## Pontos

1. Download não cai. O FOMOD escolhe arquivos dentro do zip, que continua com todos os modelos. Só cai o disco instalado. Reduzir o download exigiria um zip por combinação, o que não é viável.
2. Disco instalado. Desmarcar ja, ko e zh tira cerca de 205 MiB brutos com `lex.bin`, ou cerca de 178 MiB (187 MB decimais) sem ele, que é como o pacote do MAT vem. Esses três pares ocupam cerca de 135 MB decimais do zip, que não diminui (ponto 1).
3. Próprio idioma. No MAT, SMAT e DAT, desmarcar não tem efeito: origem igual ao destino nunca entra no pacote. O PAT é diferente, porque lê texto já escrito na língua de destino. Por isso o núcleo de árabe leva ar-en ([ROTEIRO-ONDAS.md](ROTEIRO-ONDAS.md)).
4. Inglês travado. Todo caminho passa por en-X (pivô). Sem o inglês, nenhuma origem vira tradução. Inglês deve ser obrigatório, ou o motor precisa de pares diretos, que não existem para a maioria.
5. Origem desmarcada. Os textos MCM dessa língua ficam sem tradução e o menu fica misto. O detector escolhe a língua por texto; sem a origem, pode cair em outra e traduzir errado. Precisa de aviso no FOMOD.
6. Padrão. Tudo marcado por padrão, para quem só clica em Próximo não ter mudança.
7. Teste no jogo. Antes de liberar: uma origem desmarcada, inglês travado, e um caso com CJK desmarcado no menu de um mod com texto japonês.

## Recomendação

Tudo marcado por padrão, inglês travado, aviso nas origens desmarcadas. O ganho é só de disco, não de download. O PLANO.md já decidiu os dois pontos: a) o detector avisa quando a origem detectada está desmarcada; b) PAT, SMAT e DAT leem um conjunto só, vindo do núcleo.
