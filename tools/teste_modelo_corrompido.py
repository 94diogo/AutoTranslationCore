"""Teste de regressão: model.bin com cabeçalho alterado tem que sair com erro, nunca derrubar o processo.

Uso: python tools/teste_modelo_corrompido.py <tc_translate.exe>

Copia models/ar-en e altera o arquivo de quatro jeitos:
  1. numHeaders = 2^59 (conta que estourava)
  2. nameLength dos dois primeiros cabeçalhos = 2^63 cada (a soma estoura)
  3. dataLength dos dois primeiros cabeçalhos = 2^63 cada (a soma estoura e volta a valer pouco)
  4. dataLength de cada um cabe sozinho, mas a soma passa do tamanho (valor = tamanho - 1000)
Em cada caso espera código 1 e a mensagem "corrupt file". Depois confere que o modelo original
continua traduzindo (código 0). Não cobre a forma do tensor contra o dataLength (limite conhecido).
Saída: 0 se bate; 1 se falha; 2 erro de uso.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASOS = {
    "numHeaders 2^59": [(8, struct.pack("<Q", 1 << 59))],
    "nameLength 2^63 x2": [(16, struct.pack("<Q", 1 << 63)),
                           (16 + 32, struct.pack("<Q", 1 << 63))],
    "dataLength 2^63 x2": [(16 + 24, struct.pack("<Q", 1 << 63)),
                           (16 + 32 + 24, struct.pack("<Q", 1 << 63))],
}
# cada valor cabe no arquivo, mas a soma não: exercita o teste de soma de dados do headersFit
CASOS["dataLength cabe x2, soma não"] = None  # preenchido em main, com o tamanho do arquivo


def roda(tc, pasta, entrada):
    return subprocess.run([tc, pasta, entrada], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def main(argv):
    if not argv or not os.path.isfile(argv[0]):
        print(__doc__)
        return 2
    tc = os.path.abspath(argv[0])
    origem = os.path.join(RAIZ, "models", "ar-en")
    entrada = os.path.join(RAIZ, "golden", "origens-novas", "input_ar-en.txt")
    original = open(os.path.join(origem, "model.bin"), "rb").read()
    tmp = tempfile.mkdtemp(prefix="tc-corrompido-")
    falhas = []
    try:
        tam = len(original)
        CASOS["dataLength cabe x2, soma não"] = [(16 + 24, struct.pack("<Q", tam - 1000)),
                                                 (16 + 32 + 24, struct.pack("<Q", tam - 1000))]
        for nome, trocas in CASOS.items():
            pasta = os.path.join(tmp, nome.replace(" ", "_"))
            os.makedirs(pasta)
            for arq in ("vocab.src.spm", "vocab.trg.spm"):
                shutil.copyfile(os.path.join(origem, arq), os.path.join(pasta, arq))
            dados = bytearray(original)
            for off, valor in trocas:
                dados[off:off + len(valor)] = valor
            open(os.path.join(pasta, "model.bin"), "wb").write(bytes(dados))
            r = roda(tc, pasta, entrada)
            ok = r.returncode == 1 and "corrupt file" in (r.stdout + r.stderr)
            print(f"{nome}: exit {r.returncode} ->", "erro limpo" if ok else "FALHA")
            if not ok:
                falhas.append(nome)
        r2 = roda(tc, origem, entrada)
        orig_ok = r2.returncode == 0 and r2.stdout.strip() != ""
        print("modelo original: exit", r2.returncode, "->", "traduz" if orig_ok else "FALHA")
        if not orig_ok:
            falhas.append("original")
        print("RESULTADO:", "OK" if not falhas else "FALHOU " + ", ".join(falhas))
        return 0 if not falhas else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
