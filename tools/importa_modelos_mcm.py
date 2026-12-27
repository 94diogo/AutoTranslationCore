"""Copia os pares en-X que o núcleo ainda não tem, a partir de models/ do MCM, e grava o manifest.json.

Uso:
  python tools/importa_modelos_mcm.py <pasta models do MCM>

Os arquivos são os mesmos do registro da Mozilla (MPL-2.0), baixados pelo MCM (translator/tools/fetch_models.py).
O SHA-256 e o tamanho de cada arquivo vêm do models/sources.json do MCM, e são conferidos aqui antes de copiar.
A data do registro vem do cabeçalho de models/SOURCES.md do MCM (registro gerado em 2026-12-24T00:44:16Z).
Pares que já existem no núcleo não são alterados.
"""
import hashlib
import json
import os
import shutil
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESTINO_MODELOS = os.path.join(RAIZ, "models")
ARQUIVOS = ["model.bin", "vocab.src.spm", "vocab.trg.spm"]
PARES = ["en-pt", "en-ru", "en-ja", "en-zh", "en-es", "en-ko", "en-it", "en-de", "en-fr", "en-pl"]
REGISTRO = "https://storage.googleapis.com/moz-fx-translations-data--303e-prod-translations-data/db/models.json"
REGISTRO_DATA = "2026-12-24T00:44:16Z"


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    origem = os.path.abspath(argv[0])
    with open(os.path.join(origem, "sources.json"), encoding="utf-8") as f:
        fontes = json.load(f)
    for par in PARES:
        if par not in fontes:
            raise SystemExit(f"{par} não está em sources.json do MCM")
        entrada = fontes[par]
        esperado = {a["name"]: a for a in entrada["files"]}
        origem_par = os.path.join(origem, par)
        for nome in ARQUIVOS:
            caminho = os.path.join(origem_par, nome)
            if not os.path.isfile(caminho):
                raise SystemExit(f"falta {caminho}")
            if os.path.getsize(caminho) != esperado[nome]["bytes"]:
                raise SystemExit(f"{par}/{nome}: tamanho diferente do registro")
            if sha256(caminho) != esperado[nome]["sha256"]:
                raise SystemExit(f"{par}/{nome}: SHA-256 diferente do registro")
        destino = os.path.join(DESTINO_MODELOS, par)
        if os.path.isdir(destino):
            print(f"{par}: já existe no núcleo, não alterado")
            continue
        os.makedirs(destino)
        for nome in ARQUIVOS:
            shutil.copyfile(os.path.join(origem_par, nome), os.path.join(destino, nome))
        origem_lingua, destino_lingua = par.split("-", 1)
        manifesto = {
            "pair": par,
            "source": origem_lingua,
            "target": destino_lingua,
            "architecture": entrada["variant"],
            "releaseStatus": entrada["releaseStatus"],
            "registry": REGISTRO,
            "registryDate": REGISTRO_DATA,
            "license": "MPL-2.0 (Firefox Translations)",
            "lexicalShortlist": "not used in v1 (MCM uses --no-shortlist)",
            "files": {
                nome: {"bytes": esperado[nome]["bytes"], "sha256": esperado[nome]["sha256"]} for nome in ARQUIVOS
            },
        }
        with open(os.path.join(destino, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(manifesto, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"{par}: copiado e conferido ({entrada['variant']}, {entrada['releaseStatus']})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
