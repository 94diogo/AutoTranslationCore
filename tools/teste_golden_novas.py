"""Teste de regressão do golden das línguas novas.

Roda tc_translate em golden/input_en.txt para cada par en-X e compara a saída com
golden/output_en-X.txt, linha por linha. A referência foi gerada pelo próprio motor
(não revisada por pessoa): o teste acusa mudança, não diz se a tradução está certa.

Também conta, sem reprovar, as linhas em que um marcador do texto original ({}, %d,
%s, \\n literal) não aparece na tradução. O mod tem de conferir isso (ver TESTES.md).

Uso:
  python teste_golden_novas.py <caminho_completo_do_tc_translate.exe> [pasta_do_repositório]

Também confere cada referência com golden/MANIFESTO-SHA256.txt: hash que não bate ou linha ausente conta como divergência (código 1).

Saída: 0 se todas batem com a referência e com o MANIFESTO; 1 se alguma diverge ou falta no MANIFESTO; 2 erro de uso, de execução ou MANIFESTO ausente.
"""
import hashlib
import os
import subprocess
import sys

PARES = ["ar", "ur", "mr", "zh_hant", "id", "hi", "bn", "is", "vi"]
MARCADORES = ["{}", "%d", "%s", "\\n"]


def contar_marcadores(linha):
    return {m: linha.count(m) for m in MARCADORES if linha.count(m)}


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    exe = os.path.abspath(argv[0])
    if not os.path.isfile(exe):
        print(f"tc_translate não encontrado: {exe}")
        return 2
    raiz = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    entrada = os.path.join(raiz, "golden", "input_en.txt")
    try:
        with open(os.path.join(raiz, "golden", "MANIFESTO-SHA256.txt"), encoding="utf-8-sig") as h:
            manifesto = {}
            for linha in h.read().splitlines():
                partes = linha.split()
                if len(partes) == 2:
                    manifesto[partes[1]] = partes[0].upper()
    except (OSError, UnicodeDecodeError) as erro:
        print(f"MANIFESTO não lê: {erro}")
        return 2
    try:
        with open(entrada, encoding="utf-8", newline="") as h:
            origens = h.read().replace("\r\n", "\n").split("\n")
    except (OSError, UnicodeDecodeError) as erro:
        print(f"entrada não lê: {erro}")
        return 2
    falhou = False
    for p in PARES:
        pasta = os.path.join(raiz, "models", f"en-{p}")
        esperado = os.path.join(raiz, "golden", f"output_en-{p}.txt")
        try:
            with open(esperado, encoding="utf-8", newline="") as h:
                referencia = h.read().replace("\r\n", "\n")
        except (OSError, UnicodeDecodeError) as erro:
            print(f"en-{p}: referência não lê: {erro}")
            return 2
        r = subprocess.run([exe, pasta, entrada], capture_output=True)
        if r.returncode != 0:
            print(f"en-{p}: tc_translate saiu com {r.returncode}")
            return 2
        try:
            obtido = r.stdout.decode("utf-8").replace("\r\n", "\n")
        except UnicodeDecodeError as erro:
            print(f"en-{p}: saída não está em UTF-8: {erro}")
            return 2
        with open(esperado, "rb") as h:
            digest = hashlib.sha256(h.read()).hexdigest().upper()
        registrado = manifesto.get(f"output_en-{p}.txt")
        if registrado is None:
            falhou = True
            print(f"en-{p}: sem linha no MANIFESTO-SHA256.txt")
        elif registrado != digest:
            falhou = True
            print(f"en-{p}: arquivo de referência não bate com o MANIFESTO ({digest[:16]} x {registrado[:16]})")
        if obtido == referencia:
            print(f"en-{p}: igual ao golden (sha256 {digest[:16]})")
        else:
            falhou = True
            print(f"en-{p}: DIFERENTE do golden")
            for i, (a, b) in enumerate(zip(referencia.split("\n"), obtido.split("\n")), 1):
                if a != b:
                    print(f"   linha {i}: esperado {a!r}, obtido {b!r}")
                    break
        perdidos = 0
        for orig, trad in zip(origens, obtido.split("\n")):
            if any(orig.count(m) != trad.count(m) for m in MARCADORES):
                perdidos += 1
        print(f"   linhas com marcador diferente do original: {perdidos} (aviso, não reprova)")
    return 1 if falhou else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
