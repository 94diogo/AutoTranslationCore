"""Simula a instalação de um zip do núcleo pelo FOMOD, sem Vortex nem MO2.

Uso:
  python tools/simula_fomod.py <zip>

Para cada cenário de seleção, monta o conjunto de arquivos que o instalador copiaria
(os requisitos mais as caixas marcadas) e confere:
  - as origens instaladas são exatamente as escolhidas (inglês sempre presente)
  - nenhum arquivo vem de duas fontes diferentes com destinos diferentes
  - todo destino fica dentro de SKSE\\Plugins\\TranslationCore
  - no cenário padrão, cada modelo instalado bate com o SHA-256 do manifest
Cenários: padrão (caixas "Recommended" marcadas), nenhuma origem, e só japonês e coreano.

Saída: 0 se tudo bate; 1 se falha; 2 erro de uso.
"""
import hashlib
import os
import re
import sys
import zipfile
import json
import xml.dom.minidom

BASE = "SKSE\\Plugins\\TranslationCore"


def norm(p):
    return p.replace("\\", "/")


def ler_modulo(z):
    doc = xml.dom.minidom.parseString(z.read("fomod/ModuleConfig.xml"))
    requeridos = []
    for pai in doc.getElementsByTagName("requiredInstallFiles"):
        for el in pai.childNodes:
            if el.nodeType == el.ELEMENT_NODE and el.tagName in ("file", "folder"):
                requeridos.append((el.tagName, el.getAttribute("source"), el.getAttribute("destination")))
    plugins = []
    for pl in doc.getElementsByTagName("plugin"):
        nome = pl.getAttribute("name")
        arquivos = []
        for el in pl.getElementsByTagName("folder") + pl.getElementsByTagName("file"):
            arquivos.append((el.tagName, el.getAttribute("source"), el.getAttribute("destination")))
        tipo = pl.getElementsByTagName("type")[0].getAttribute("name")
        # a fonte opcional (fonts_en.swf) não é origem: vai para Interface, fora do núcleo, e não tem par
        fonte = any(os.path.basename(norm(src)) == "fonts_en.swf" for _, src, _ in arquivos)
        plugins.append({"nome": nome, "arquivos": arquivos, "padrao": tipo == "Recommended", "fonte": fonte})
    return requeridos, plugins


def pares_do_destino(destino):
    """en não tem par próprio (é o pivô); pl é só destino (sem pl-en)."""
    pares = []
    if destino != "en":
        pares.append(f"en-{destino}")
    if destino not in ("en", "pl"):
        pares.append(f"{destino}-en")
    return pares


def codigo(nome_plugin):
    m = re.search(r"\((\S+)\)$", nome_plugin)
    return m.group(1) if m else nome_plugin


def instala(z, requeridos, plugins, escolhidos):
    """Devolve {destino normalizado: origem no zip} e a lista de conflitos."""
    entradas = [n for n in z.namelist() if not n.endswith("/")]
    alvo = {}
    conflitos = []

    def adiciona(tag, src, dst):
        s = norm(src)
        d = norm(dst)
        if tag == "file":
            pares = [(s, d)] if s in entradas else []
        else:
            pares = [(e, d + e[len(s):]) for e in entradas if e == s or e.startswith(s + "/")]
        for origem, destino in pares:
            if destino in alvo and alvo[destino] != origem:
                conflitos.append((destino, alvo[destino], origem))
            alvo[destino] = origem

    for tag, s, d in requeridos:
        adiciona(tag, s, d)
    for pl in plugins:
        if pl["nome"] in escolhidos:
            for tag, s, d in pl["arquivos"]:
                adiciona(tag, s, d)
    return alvo, conflitos


def main(argv):
    if not argv or not os.path.isfile(argv[0]):
        print(__doc__)
        return 2
    caminho = os.path.abspath(argv[0])
    z = zipfile.ZipFile(caminho)
    requeridos, plugins = ler_modulo(z)
    # os <file> obrigatórios têm que existir no zip; senão o instalador falha na hora
    faltam_req = [s for tag, s, _ in requeridos
                  if tag == "file" and norm(s) not in set(z.namelist())]
    todos = [p["nome"] for p in plugins if not p["fonte"]]
    padrao = [p["nome"] for p in plugins if p["padrao"] and not p["fonte"]]
    so_ja_ko = [n for n in todos if codigo(n) in ("ja", "ko")]

    cenarios = [
        ("padrão (caixas marcadas por padrão)", padrao),
        ("nenhuma origem", []),
        ("só japonês e coreano", so_ja_ko),
    ]
    falhas = [f"arquivo obrigatório do FOMOD ausente no zip: {s}" for s in faltam_req]
    # FOMOD vazio não instala nada: tem que haver requisitos e plugins
    if not requeridos:
        falhas.append("FOMOD sem requiredInstallFiles")
    if not plugins:
        falhas.append("FOMOD sem plugins")
    # o par do próprio idioma é obrigatório: en-<destino> e <destino>-en
    pastas_req = [norm(s).rstrip("/").split("/")[-1] for tag, s, _ in requeridos if tag == "folder"]
    # o destino vem do nome do zip; os dois pares obrigatórios têm que ser exatamente os dele
    m_dest = re.match(r"TranslationCore-(.+)-\d+\.\d+\.\d+\.zip$", os.path.basename(caminho))
    destino = m_dest.group(1) if m_dest else None
    if destino is None:
        falhas.append("nome do zip não segue TranslationCore-<destino>-<versão>.zip")
    elif sorted(pastas_req) != sorted(pares_do_destino(destino)):
        falhas.append(f"FOMOD: pares obrigatórios {sorted(pastas_req)} não são {pares_do_destino(destino)}")
    # avisos da licença são obrigatórios
    if not any(norm(s).endswith("THIRD-PARTY.txt") for _, s, _ in requeridos):
        falhas.append("FOMOD sem THIRD-PARTY.txt")
    if not any(norm(s).endswith("LICENSE.txt") for _, s, _ in requeridos):
        falhas.append("FOMOD sem LICENSE.txt")
    print("zip:", caminho)
    print("origens no FOMOD:", len(todos), "| marcadas por padrão:", len(padrao))

    if not padrao:
        falhas.append("nenhuma origem marcada por padrão (cenário padrão ficaria vazio)")
    for titulo, escolhidos in cenarios:
        if not escolhidos and not titulo.lower().startswith("nenhum"):
            falhas.append(f"{titulo}: cenário sem origens escolhidas (teste vazio)")
            continue
        alvo, conflitos = instala(z, requeridos, plugins, escolhidos)
        # pares instalados: o nome da pasta models/<par>/ de cada destino
        pares = {m.group(1) for d in alvo for m in [re.search(r"/models/([^/]+)/", norm(d))] if m}
        # pares obrigatórios: as pastas do bloco de requisitos (en-<destino> e <destino>-en)
        obrig = {norm(s).rstrip("/").split("/")[-1] for tag, s, _ in requeridos if tag == "folder"}
        instalados_origens = sorted(pares - obrig)
        esperado_origens = sorted(codigo(n) + "-en" for n in escolhidos)
        ok_origens = instalados_origens == esperado_origens
        print("   pares obrigatórios:", sorted(obrig), "| pares instalados:", len(pares))
        # a fonte opcional vai para Interface (exceção conhecida, a mesma de teste_pacote_nucleo.py)
        fora = [d for d in alvo if not norm(d).startswith(norm(BASE))
                and os.path.basename(norm(d)) != "fonts_en.swf"]
        dentro = not fora
        print(f"\n== {titulo}: {len(escolhidos)} origens escolhidas")
        print("   pares instalados:", len(pares), "| origens instaladas:", len(instalados_origens))
        print("   origens batem com a escolha:", ok_origens)
        print("   conflitos:", len(conflitos), "| destinos fora de SKSE\\Plugins\\TranslationCore:", len(fora))
        print("   arquivos a copiar:", len(alvo))
        if not ok_origens:
            falhas.append(f"{titulo}: origens instaladas {instalados_origens} != {esperado_origens}")
        if conflitos:
            falhas.append(f"{titulo}: conflitos {conflitos[:3]}")
        if not dentro:
            falhas.append(f"{titulo}: destinos fora da pasta do núcleo {fora[:3]}")
        obrig_ok = all(any(f"/models/{p}/" in norm(d) for d in alvo) for p in obrig)
        if not obrig_ok:
            falhas.append(f"{titulo}: par obrigatório ausente")

        if escolhidos is padrao:
            # confere o hash de cada modelo instalado contra o manifest de dentro do zip
            manifests = {}
            for mp in [n for n in z.namelist() if n.endswith("/manifest.json")]:
                man = json.loads(z.read(mp).decode("utf-8"))
                manifests[mp[: -len("manifest.json")]] = man
            confere = 0
            for destino_arq, origem in alvo.items():
                if not origem.endswith(("model.bin", "vocab.src.spm", "vocab.trg.spm")):
                    continue
                par_dir = origem.rsplit("/", 1)[0] + "/"
                man = manifests.get(par_dir)
                if man is None:
                    falhas.append(f"sem manifest para {origem}")
                    continue
                esperado_sha = man["files"][origem.rsplit("/", 1)[1]]["sha256"]
                h = hashlib.sha256(z.read(origem)).hexdigest()
                if h != esperado_sha:
                    falhas.append(f"hash diverge instalado: {origem}")
                confere += 1
            print("   modelos com hash conferido após instalar:", confere)

    print("\nRESULTADO:", "OK" if not falhas else "FALHOU")
    for f in falhas:
        print("  -", f)
    return 0 if not falhas else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
