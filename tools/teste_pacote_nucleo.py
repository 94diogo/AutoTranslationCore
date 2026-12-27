"""Testa um zip do núcleo gerado por tools/gera_pacote_nucleo.py.

Uso:
  python tools/teste_pacote_nucleo.py <zip> <tc_translate.exe> [--extrair <pasta vazia>]

Verifica, sem instalar nada:
  1. fomod/ModuleConfig.xml e fomod/info.xml são XML válido
  2. todo caminho source= do FOMOD existe dentro do zip
  3. nenhum lex.bin no pacote
  4. todo par (toda pasta models/<par>/ do zip) tem model.bin, vocab.src.spm,
     vocab.trg.spm e manifest.json; o campo "pair" do manifest é o nome da pasta;
     os hashes batem com o manifest (lido de dentro do zip); ar-en existe
  5. a DLL dentro do zip é igual à de native/build, e está listada como requisito no FOMOD
  6. com --extrair: descompacta numa pasta vazia, copia tc_translate.exe para a pasta
     da DLL do zip (assim ele carrega a DLL do pacote) e traduz ar-en contra
     golden/origens-novas/output_ar-en.txt. Sem --extrair, a tradução não roda e o relatório diz isso.

Saída: 0 se tudo bate; 1 se alguma checagem falha; 2 erro de uso.
"""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
import xml.dom.minidom

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "SKSE/Plugins/TranslationCore"
DLL_BUILD = os.path.join(RAIZ, "native", "build", "TranslationCore.dll")
ARQUIVOS_PAR = ("model.bin", "vocab.src.spm", "vocab.trg.spm", "manifest.json")



def pares_do_destino(destino):
    """Pares obrigatórios de cada destino: en não tem par próprio (é o pivô) e pl é só destino (sem pl-en)."""
    pares = []
    if destino != "en":
        pares.append(f"en-{destino}")
    if destino not in ("en", "pl"):
        pares.append(f"{destino}-en")
    return pares

def sha_stream(fh):
    h = hashlib.sha256()
    for bloco in iter(lambda: fh.read(1 << 20), b""):
        h.update(bloco)
    return h.hexdigest()


def sha_arquivo(p):
    with open(p, "rb") as f:
        return sha_stream(f)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    zip_path, tc = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    extrair = os.path.abspath(argv[argv.index("--extrair") + 1]) if "--extrair" in argv else None
    if not os.path.isfile(zip_path) or not os.path.isfile(tc):
        print("arquivo ausente")
        return 2

    falhas = []
    z = zipfile.ZipFile(zip_path)
    nomes = set(z.namelist())
    print("zip:", zip_path, "| arquivos:", len(nomes))

    # 1. XML
    for n in ("fomod/ModuleConfig.xml", "fomod/info.xml"):
        try:
            xml.dom.minidom.parseString(z.read(n))
            print("1 XML ok:", n)
        except Exception as e:
            falhas.append(f"XML inválido {n}: {e}")

    # 2. caminhos do FOMOD (inclui os <file> obrigatórios)
    mc = z.read("fomod/ModuleConfig.xml").decode("utf-8")
    srcs = re.findall(r'source="([^"]+)"', mc)
    sem = [s for s in srcs if not any(
        n == s.replace("\\", "/") or n.startswith(s.replace("\\", "/") + "/") for n in nomes)]
    print(f"2 caminhos do FOMOD: {len(srcs)}, sem arquivo: {len(sem)}")
    falhas += [f"caminho do FOMOD sem arquivo: {s}" for s in sem]

    # 3. lex.bin
    lex = [n for n in nomes if n.endswith("lex.bin")]
    print("3 lex.bin no pacote:", len(lex))
    falhas += [f"lex.bin no pacote: {n}" for n in lex]

    # destino do zip (TranslationCore-<destino>-<versão>.zip): o par en-<destino> e <destino>-en são obrigatórios
    m_dest = re.match(r"TranslationCore-(.+)-\d+\.\d+\.\d+\.zip$", os.path.basename(zip_path))
    destino = m_dest.group(1) if m_dest else None
    if destino is None:
        falhas.append("nome do zip não segue TranslationCore-<destino>-<versão>.zip")

    # avisos e licença dentro da pasta do núcleo, e referenciados no FOMOD
    for aviso in ("LICENSE.txt", "THIRD-PARTY.txt"):
        if BASE + "/" + aviso not in nomes:
            falhas.append(f"{aviso} ausente no zip")
    bloco_req = re.search(r"<requiredInstallFiles>.*?</requiredInstallFiles>", mc, re.S)
    bloco_req = bloco_req.group(0) if bloco_req else ""
    # os avisos no zip têm que ser os do repositório (não o aviso antigo do MCM, nem um arquivo vazio)
    for aviso in ("LICENSE.txt", "THIRD-PARTY.txt"):
        repo = os.path.join(RAIZ, "LICENSE" if aviso == "LICENSE.txt" else "licenses/THIRD-PARTY.txt")
        if os.path.isfile(repo) and BASE + "/" + aviso in nomes:
            if z.read(BASE + "/" + aviso) != open(repo, "rb").read():
                falhas.append(f"{aviso} no zip diferente do arquivo do repositório")
    for aviso in ("LICENSE.txt", "THIRD-PARTY.txt"):
        if ("TranslationCore\\" + aviso) not in bloco_req:
            falhas.append(f"{aviso} não está em requiredInstallFiles")
    # os pares do zip e os do FOMOD têm que ser os mesmos (nenhum sobrando, nenhum faltando)
    pares_fomod = {m.group(1) for m in re.finditer(r'<folder source="[^"]*models\\([^"\\]+)"', mc)}


    # 3b. cada <file>/<folder> do FOMOD: origem e destino iguais (pelo XML, não por regex),
    # e tudo dentro de SKSE\\Plugins\\TranslationCore; troca de origem com destino não passa
    try:
        doc = xml.dom.minidom.parseString(z.read("fomod/ModuleConfig.xml"))
        for el in doc.getElementsByTagName("file") + doc.getElementsByTagName("folder"):
            src = el.getAttribute("source")
            dst = el.getAttribute("destination")
            if src != dst:
                falhas.append(f"FOMOD: origem e destino diferentes: {src} -> {dst}")
            dst_norm = dst.replace("/", "\\")
            # a única exceção é a fonte opcional, que vai para Data\Interface\fonts_en.swf
            fonte_ok = dst_norm == "Interface\\fonts_en.swf" and src == dst
            if not dst_norm.startswith(BASE.replace("/", "\\") + "\\") and not fonte_ok:
                falhas.append(f"FOMOD: destino fora do núcleo: {dst}")
        pares_req = {el.getAttribute("source").replace("/", "\\").split("\\")[-1]
                     for pai in doc.getElementsByTagName("requiredInstallFiles")
                     for el in pai.getElementsByTagName("folder")}
        if destino and pares_req != set(pares_do_destino(destino)):
            falhas.append(f"FOMOD: pares obrigatórios {sorted(pares_req)} não são os do destino {destino}")
    except Exception as e:
        falhas.append(f"FOMOD não lido pelo parser XML: {e}")

    # 4. todo par é uma pasta SKSE/Plugins/TranslationCore/models/<par>/ com os quatro arquivos e um manifest certo
    prefixo = BASE + "/models/"
    pastas_par = sorted({m.group(1) for n in nomes
                         for m in [re.match(r"^(" + re.escape(prefixo) + r"[^/]+/)", n)] if m})
    fora = [n for n in nomes if "models/" in n and not n.startswith(prefixo)]
    if fora:
        falhas.append(f"arquivos de modelo fora de {prefixo}: {fora[:3]}")
    print(f"4 pares no zip: {len(pastas_par)}")
    pares_zip = {p.rstrip("/").split("/")[-1] for p in pastas_par}
    if pares_fomod != pares_zip:
        falhas.append(f"pares do zip e do FOMOD diferentes: só no zip {sorted(pares_zip - pares_fomod)}, só no FOMOD {sorted(pares_fomod - pares_zip)}")
    if not pastas_par:
        falhas.append("nenhum par no zip")
    if not any(p == prefixo + "ar-en/" for p in pastas_par):
        falhas.append("par ar-en ausente")
    if destino:
        for par in pares_do_destino(destino):
            if prefixo + par + "/" not in pastas_par:
                falhas.append(f"par obrigatório do destino ausente: {par}")
            # e tem que estar no bloco de requisitos, com origem e destino iguais no caminho relativo
            if not re.search(r'<folder source="[^"]*models\\' + par + r'"', bloco_req):
                falhas.append(f"par obrigatório {par} fora de requiredInstallFiles")
    total = 0
    for pasta in pastas_par:
        faltam = [a for a in ARQUIVOS_PAR if pasta + a not in nomes]
        if faltam:
            falhas.append(f"{pasta} sem {', '.join(faltam)}")
            continue
        man = json.loads(z.read(pasta + "manifest.json").decode("utf-8"))
        nome_pasta = pasta.rstrip("/").split("/")[-1]
        if man.get("pair") != nome_pasta:
            falhas.append(f"manifest de {pasta} diz pair={man.get('pair')}")
        # o manifest do zip tem que bater com o do repositório (modelo e manifest trocados juntos passariam)
        local = os.path.join(RAIZ, "models", nome_pasta, "manifest.json")
        if os.path.isfile(local):
            with open(local, encoding="utf-8") as f:
                ref = json.load(f)
            for arq in ("model.bin", "vocab.src.spm", "vocab.trg.spm"):
                if ref.get("files", {}).get(arq, {}).get("sha256") != man["files"].get(arq, {}).get("sha256"):
                    falhas.append(f"manifest de {pasta} diverge do repositório em {arq}")
        else:
            falhas.append(f"{nome_pasta}: sem manifest.json no repositório para comparar")
        for nome in ("model.bin", "vocab.src.spm", "vocab.trg.spm"):
            info = man["files"].get(nome)
            arq = pasta + nome
            if info is None:
                falhas.append(f"{arq} fora do manifest")
                continue
            with z.open(arq) as fh:
                h = sha_stream(fh)
            total += 1
            if h != info["sha256"]:
                falhas.append(f"hash diverge: {arq}")
    print(f"   arquivos de modelo conferidos: {total}")

    # 5a. a DLL não pode levar caminho do PC do autor (__FILE__ do compilador)
    if dll_nome_existe := (BASE + "/TranslationCore.dll" in nomes):
        bruto = z.read(BASE + "/TranslationCore.dll")
        for trecho in (b"C:\\Claude", b"Diogo", b"MEU COMPUTADOR", b"Users\\"):
            if trecho in bruto:
                falhas.append(f"DLL contém caminho/nome do autor: {trecho!r}")
    # 5. a DLL do zip é a compilada e está no FOMOD
    dll_nome = BASE + "/TranslationCore.dll"
    if dll_nome not in nomes:
        falhas.append("DLL ausente no zip")
    else:
        if not os.path.isfile(DLL_BUILD):
            falhas.append("native/build/TranslationCore.dll não existe para comparar")
        else:
            with z.open(dll_nome) as fh:
                dll_zip = sha_stream(fh)
            dll_ok = dll_zip == sha_arquivo(DLL_BUILD)
            print("5 DLL do zip igual à de native/build:", dll_ok)
            if not dll_ok:
                falhas.append("DLL do zip diferente da de native/build (pacote antigo?)")
        listada = re.search(r'<requiredInstallFiles>.*?</requiredInstallFiles>', mc, re.S)
        if not listada or "TranslationCore\\TranslationCore.dll" not in listada.group(0):
            falhas.append("a DLL não está listada em requiredInstallFiles do FOMOD")

    # 6. extrair e traduzir com a DLL do próprio pacote
    traducao = "não rodou (use --extrair)"
    if extrair:
        os.makedirs(extrair, exist_ok=True)
        if os.listdir(extrair):
            print("pasta de extração não está vazia")
            return 2
        z.extractall(extrair)
        base_dir = os.path.join(extrair, *BASE.split("/"))
        shutil.copyfile(tc, os.path.join(base_dir, "tc_translate.exe"))
        ar = os.path.join(base_dir, "models", "ar-en")
        entrada = os.path.join(RAIZ, "golden", "origens-novas", "input_ar-en.txt")
        ref = os.path.join(RAIZ, "golden", "origens-novas", "output_ar-en.txt")
        if not os.path.isfile(entrada) or not os.path.isfile(ref):
            falhas.append("golden de ar-en ausente")
        else:
            saida = subprocess.run([os.path.join(base_dir, "tc_translate.exe"), ar, entrada],
                                   capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", cwd=base_dir)
            with io.open(ref, encoding="utf-8") as f:
                esperado = f.read()
            ok = saida.returncode == 0 and saida.stdout == esperado
            traducao = "igual à referência" if ok else f"DIFERE (exit {saida.returncode})"
            if not ok:
                falhas.append("tradução do pacote extraído diverge da referência")
    print("6 tradução com a DLL do pacote, ar-en:", traducao)

    print("RESULTADO:", "OK" if not falhas else "FALHOU")
    for f in falhas:
        print("  -", f)
    return 0 if not falhas else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
