"""Checagem de ida e volta, sem revisor nativo.

Para cada idioma X: traduz golden/input_en.txt com en-X e depois traduz o resultado
de volta com X-en. Compara o texto de volta com o original em inglês com chrF
(n-gramas de caracteres, sem dependências). Também confere se os tokens que o
motor protege (%s, %d, $Chave, {}) voltam na mesma quantidade.

Não substitui revisão humana: mede se o sentido sobrevive à ida e volta.

Uso:
  python tools/teste_ida_volta.py <tc_translate.exe> <pasta_models> [idiomas...]
Saída: uma linha por idioma com chrF médio e contagem de tokens conferidos.
"""
import os, re, subprocess, sys, tempfile
from collections import Counter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRADA = os.path.join(RAIZ, "golden", "input_en.txt")
TOKEN = re.compile(r"%[sd]|\$[A-Za-z_][A-Za-z0-9_]*|\{\}")


def traduz(exe, modelo_dir, linhas):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as f:
        f.write("\n".join(linhas) + "\n")
        caminho = f.name
    try:
        r = subprocess.run([exe, modelo_dir, caminho], capture_output=True, timeout=600)
        if r.returncode != 0:
            sys.exit(f"tc_translate falhou em {modelo_dir}: rc {r.returncode} {r.stderr.decode(errors='replace')[:300]}")
        saida = r.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n").split("\n")
        if saida and saida[-1] == "":
            saida = saida[:-1]
        if len(saida) != len(linhas):
            sys.exit(f"{modelo_dir}: {len(saida)} linhas de saída para {len(linhas)} de entrada")
        return saida
    finally:
        os.unlink(caminho)


def chrf(ref, hip, n=6, beta=2.0):
    """chrF simplificado: média de precisão e revocação de n-gramas de caracteres (1..n)."""
    ref, hip = ref.replace(" ", ""), hip.replace(" ", "")
    if not ref or not hip:
        return 0.0
    escore = []
    for k in range(1, n + 1):
        cr = Counter(ref[i:i + k] for i in range(len(ref) - k + 1))
        ch = Counter(hip[i:i + k] for i in range(len(hip) - k + 1))
        if not cr or not ch:
            continue
        acerto = sum((cr & ch).values())
        p = acerto / sum(ch.values())
        r = acerto / sum(cr.values())
        if p + r > 0:
            escore.append(((1 + beta ** 2) * p * r) / (beta ** 2 * p + r))
    return sum(escore) / len(escore) if escore else 0.0


def conta_tokens_ok(orig, volta):
    """Tokens que existem no original e voltam na mesma quantidade."""
    a, b = Counter(TOKEN.findall(orig)), Counter(TOKEN.findall(volta))
    return sum((a & b).values()), sum(a.values())


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    exe, models = sys.argv[1], sys.argv[2]
    idiomas = sys.argv[3:] or ["ar", "ur", "mr", "zh_hant", "hi", "bn", "id", "vi", "is"]
    with open(ENTRADA, encoding="utf-8-sig") as f:
        originais = [l.rstrip("\n") for l in f]
    print(f"linhas: {len(originais)} | referência: chrF ida e volta, tokens conferidos")
    for x in idiomas:
        ida_dir = os.path.join(models, f"en-{x}")
        volta_dir = os.path.join(models, f"{x}-en")
        if not (os.path.isfile(os.path.join(ida_dir, "model.bin")) and os.path.isfile(os.path.join(volta_dir, "model.bin"))):
            print(f"{x}: sem par en-{x} ou {x}-en, pulado")
            continue
        no_x = traduz(exe, ida_dir, originais)
        volta = traduz(exe, volta_dir, no_x)
        escores = [chrf(o, v) for o, v in zip(originais, volta)]
        ok = tot = 0
        for o, v in zip(originais, volta):
            a, b = conta_tokens_ok(o, v)
            ok += a
            tot += b
        media = sum(escores) / len(escores)
        pior = min(escores)
        print(f"{x}: chrF medio {media:.3f} | pior linha {pior:.3f} | tokens {ok}/{tot}")


if __name__ == "__main__":
    main()
