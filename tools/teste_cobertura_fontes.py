"""Confere se as fontes cobrem os caracteres que o núcleo produz.

Uso:
  python teste_cobertura_fontes.py <saida.txt> [<saida.txt> ...] -- <fonte.ttf|.ttc> [...]

Cada <saida.txt> é a saída do tc_translate (uma tradução por linha). Conta os
caracteres fora do ASCII de cada arquivo e lista, para cada fonte, os que ela não tem.

Para um mod, passe só a fonte que vai no mod: a regra é que cada caractere esteja
nas fontes dadas. Com mais de uma fonte, o resultado vale para a união delas.

Códigos de saída:
  0  cada caractere de cada arquivo está em pelo menos uma das fontes dadas
  1  algum caractere não está em nenhuma das fontes dadas
  2  erro de uso ou de entrada: fonte que não abre, arquivo que não lê (inclui
     UTF-16 e UTF-8 inválido), arquivo sem nenhum caractere fora do ASCII
     (tradução vazia ou sem traduzir)
"""
import sys
from fontTools.ttLib import TTFont, TTCollection


def cmap_de(caminho):
    cobertos = set()
    if caminho.lower().endswith(".ttc"):
        fontes = TTCollection(caminho).fonts
    else:
        fontes = [TTFont(caminho, fontNumber=0)]
    for f in fontes:
        for tabela in f["cmap"].tables:
            cobertos.update(tabela.cmap.keys())
    return cobertos


def rotulo(codigos):
    return " ".join(f"{chr(c)}(U+{c:04X})" for c in sorted(codigos))


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if "--" not in argv:
        print(__doc__)
        return 2
    i = argv.index("--")
    saidas, fontes = argv[:i], argv[i + 1:]
    if not saidas or not fontes:
        print(__doc__)
        return 2
    erro_entrada = False
    mapas = {}
    for f in fontes:
        try:
            mapas[f] = cmap_de(f)
        except Exception as erro:
            print(f"ERRO: não li a fonte {f}: {erro}")
            erro_entrada = True
    if not mapas:
        return 2
    falhou = False
    for arq in saidas:
        try:
            with open(arq, encoding="utf-8-sig") as h:
                texto = h.read()
        except (OSError, UnicodeDecodeError) as erro:
            print(f"ERRO: não li {arq}: {erro}")
            erro_entrada = True
            continue
        usados = {ord(c) for c in texto if ord(c) > 127 and not c.isspace()}
        if not usados:
            print(f"ERRO: {arq} não tem nenhum caractere fora do ASCII (tradução vazia ou não traduzida)")
            erro_entrada = True
            continue
        print(f"== {arq}: {len(usados)} caracteres não ASCII distintos")
        for f, cobertos in mapas.items():
            faltam = usados - cobertos
            nome = f.replace("\\", "/").rsplit("/", 1)[-1]
            if faltam:
                print(f"   {nome}: falta {len(faltam)}: {rotulo(faltam)}")
            else:
                print(f"   {nome}: cobre tudo")
        sem_nenhuma = {c for c in usados if not any(c in m for m in mapas.values())}
        if sem_nenhuma:
            falhou = True
            print(f"   SEM FONTE NENHUMA: {rotulo(sem_nenhuma)}")
    if erro_entrada:
        return 2
    return 1 if falhou else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
