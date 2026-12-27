"""Regressão dos pares de origem (X-en) da v1 do núcleo: 18 idiomas, sem pl (polonês é só destino).

Roda tc_translate em golden/origens-novas/input_<par>.txt para cada par e compara
com golden/origens-novas/output_<par>.txt, linha por linha. A referência foi gerada
pelo próprio motor e não foi revisada por pessoa: o teste acusa mudança, não diz se
a tradução está certa. A checagem de qualidade fica para antes de publicar.

Também confere os hashes de golden/origens-novas/MANIFESTO-SHA256.txt.

Uso:
  python teste_origens_novas.py <caminho_completo_do_tc_translate.exe> [pasta_do_repositório]

Os modelos ficam em models/<par>/ (fora do Git). Cada um é o model.bin, o
vocab.src.spm e o vocab.trg.spm (o mesmo arquivo de vocabulário nos dois lados).

Saída: 0 se tudo bate; 1 se alguma saída muda ou um hash não bate; 2 erro de uso,
de execução ou de arquivo ausente.
"""
import hashlib
import os
import subprocess
import sys

PARES = [
    # os 9 do MCM (Mozilla, base/base-memory, Release)
    "de-en", "es-en", "fr-en", "it-en", "ja-en", "ko-en", "pt-en", "ru-en", "zh-en",
    # as 4 línguas da fase de língua nova
    "ar-en", "ur-en", "mr-en", "zh_hant-en",
    # as 5 novas (tiny, Release)
    "vi-en", "bn-en", "hi-en", "id-en", "tr-en",
    # islandês (v1, entrada feita pela tradução en-is; não revisada)
    "is-en",
]


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def confere_manifesto(raiz):
    manifesto = os.path.join(raiz, "golden", "origens-novas", "MANIFESTO-SHA256.txt")
    if not os.path.isfile(manifesto):
        print("MANIFESTO ausente:", manifesto)
        return 2
    ruim = 0
    with open(manifesto, encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if not linha:
                continue
            esperado, nome = linha.split(" *", 1)
            caminho = os.path.join(raiz, "golden", "origens-novas", nome)
            if not os.path.isfile(caminho):
                print("FALTA:", nome)
                ruim += 1
            elif sha256(caminho) != esperado:
                print("HASH DIFERE:", nome)
                ruim += 1
    # cada par de PARES precisa ter entrada e saída listadas; manifesto vazio não passa
    listados = set()
    with open(manifesto, encoding="utf-8") as f:
        for linha in f:
            if " *" in linha:
                listados.add(linha.strip().split(" *", 1)[1])
    for par in PARES:
        for prefixo in ("input_", "output_"):
            if prefixo + par + ".txt" not in listados:
                print("NÃO LISTADO NO MANIFESTO:", prefixo + par + ".txt")
                ruim += 1
    return 1 if ruim else 0


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    exe = os.path.abspath(argv[0])
    raiz = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if not os.path.isfile(exe):
        print("tc_translate não encontrado:", exe)
        return 2

    codigo = confere_manifesto(raiz)
    if codigo == 2:
        return 2

    falhas = codigo
    for par in PARES:
        pasta = os.path.join(raiz, "models", par)
        entrada = os.path.join(raiz, "golden", "origens-novas", f"input_{par}.txt")
        referencia = os.path.join(raiz, "golden", "origens-novas", f"output_{par}.txt")
        for caminho in (pasta, entrada, referencia):
            if not os.path.exists(caminho):
                print("ausente:", caminho)
                return 2
        r = subprocess.run([exe, pasta, entrada], capture_output=True)
        if r.returncode != 0:
            print(f"{par}: tc_translate saiu com {r.returncode}: {r.stderr.decode('utf-8', 'replace')}")
            return 2
        saida = r.stdout.decode("utf-8")
        with open(referencia, encoding="utf-8") as f:
            ref = f.read()
        if saida.replace("\r\n", "\n") == ref.replace("\r\n", "\n"):
            print(f"{par}: igual à referência ({saida.count(chr(10))} linhas)")
        else:
            print(f"{par}: DIFERE da referência")
            falhas = 1
    print("RESULTADO:", "OK" if falhas == 0 else "FALHA")
    return falhas


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
