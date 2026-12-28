"""Publica uma versão nova do Auto Translation Core no Nexus (mod 205544) pela API v3.

Para cada idioma em releases/<versão>/upload/TranslationCore-<destino>-<versão>.zip, o arquivo de mesmo nome da
página ganha uma nova versão (a antiga é arquivada). A página (descrição e resumo) não muda. O changelog vem de
releases/<versão>/upload/changelog.txt (primeira linha é a versão, o resto são os itens).

Fluxo em duas fases:
  1. confere os zips e os nomes na página; envia todos os zips (uma falha aqui não muda nada na página);
  2. publica cada arquivo e depois adiciona o changelog.
Um arquivo que já está na versão pedida é pulado, então dá para rodar de novo depois de uma falha.

A chave vem da variável de ambiente NEXUS_API_KEY. Sem --go só mostra o plano.

    python tools/nexus_core_update.py 0.3.0          # plano
    python tools/nexus_core_update.py 0.3.0 --go     # envia
"""
import hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nexus_file as nf  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# destino do pacote -> nome EXATO do arquivo ativo na página (alguns têm sufixo de versão "0.1.4")
PAGINA = {
    "ar": "Auto Translation Core - Arabic 0.1.4",
    "bn": "Auto Translation Core - Bengali 0.1.4",
    "de": "Auto Translation Core - German",
    "en": "Auto Translation Core - English",
    "es": "Auto Translation Core - Spanish",
    "fr": "Auto Translation Core - French",
    "hi": "Auto Translation Core - Hindi 0.1.4",
    "is": "Auto Translation Core - Icelandic 0.1.4",
    "it": "Auto Translation Core - Italian",
    "ja": "Auto Translation Core - Japanese",
    "ko": "Auto Translation Core - Korean",
    "mr": "Auto Translation Core - Marathi 0.1.4",
    "pl": "Auto Translation Core - Polish",
    "pt": "Auto Translation Core - Portuguese",
    "ru": "Auto Translation Core - Russian",
    "ur": "Auto Translation Core - Urdu 0.1.4",
    "vi": "Auto Translation Core - Vietnamese 0.1.4",
    "zh": "Auto Translation Core - Simplified Chinese",
    "zh_hant": "Auto Translation Core - Traditional Chinese 0.1.4",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def tem_versao(key, file_id, versao):
    versoes = nf.call("GET", f"/mod-files/{file_id}/versions", key)["data"]["versions"]
    print(f"    arquivo {file_id} versões: {[v.get('version') for v in versoes]}")
    return any(v.get("version") == versao for v in versoes)


def publica(key, mod_id, versao, uid, nome, descricao, file_id):
    corpo = {"upload_id": uid, "name": nome, "version": versao, "description": descricao,
             "file_category": "main", "update_mod_version": False}
    if file_id:
        corpo["archive_existing_file"] = True
        r = nf.call("POST", f"/mod-files/{file_id}/versions", key, corpo)
        print(f"  nova versão: {nome} -> {json.dumps(r.get('data', {}).get('version', {}))}")
    else:
        corpo["mod_id"] = mod_id
        r = nf.call("POST", "/mod-files", key, corpo)
        print(f"  arquivo novo: {nome} -> {r.get('data', {}).get('id')}")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    versao, go = sys.argv[1], "--go" in sys.argv
    key = os.environ.get("NEXUS_API_KEY", "")
    if not key:
        sys.exit("NEXUS_API_KEY não definida")
    up = os.path.join(RAIZ, "releases", versao, "upload")
    cl_path = os.path.join(up, "changelog.txt")
    if not os.path.isfile(cl_path):
        sys.exit("falta releases/<versão>/upload/changelog.txt")

    mod = nf.call("GET", f"/games/{nf.GAME}/mods/{nf.MOD}", key)["data"]
    mod_id = mod["id"]
    arquivos = nf.call("GET", f"/mods/{mod_id}/files", key)["data"]["mod_files"]
    ativos = {}
    for f in arquivos:
        if f.get("is_active"):
            ativos.setdefault(f.get("name"), []).append(f)
    print(f"mod: {mod.get('name')} (id {mod_id})")

    plano = []
    erros = []
    for destino, nome in PAGINA.items():
        zip_path = os.path.join(up, f"TranslationCore-{destino}-{versao}.zip")
        if not os.path.isfile(zip_path):
            erros.append(f"{destino}: zip ausente ({zip_path})")
            continue
        com_nome = ativos.get(nome, [])
        if len(com_nome) != 1:
            erros.append(f"{nome}: {len(com_nome)} arquivos ativos com este nome (esperado 1)")
            continue
        file_id = com_nome[0]["id"]
        desc_path = os.path.join(RAIZ, "nexus", "arquivos", f"{destino}.txt")
        if not os.path.isfile(desc_path):
            erros.append(f"{destino}: descrição ausente ({desc_path})")
            continue
        if tem_versao(key, file_id, versao):
            print(f"  {nome}: já está em {versao}, pulado")
            continue
        plano.append((zip_path, nome, file_id, open(desc_path, encoding="utf-8").read().strip()))
        print(f"  {nome} <- {os.path.basename(zip_path)} ({os.path.getsize(zip_path)} bytes, sha256 {sha256(zip_path)[:16]}...)")

    if erros:
        sys.exit("parado antes de enviar:\n  " + "\n  ".join(erros))
    if not go:
        print(f"plano: {len(plano)} arquivos. Nada enviado; use --go.")
        return

    uploads = []
    for zip_path, nome, file_id, desc in plano:
        uid = nf.upload(key, zip_path)
        uploads.append((uid, nome, file_id, desc))
        print(f"  enviado: {nome}")
    for uid, nome, file_id, desc in uploads:
        try:
            publica(key, mod_id, versao, uid, nome, desc, file_id)
        except SystemExit:
            raise
        except Exception as e:
            sys.exit(f"  {nome}: erro de rede ({e}). O servidor pode ter aceitado: confira a aba de arquivos antes de rodar de novo.")

    texto = open(cl_path, encoding="utf-8").read().split("\n", 1)[-1].strip()
    if plano and texto:
        nf.call("POST", f"/mods/{mod_id}/changelogs", key, {"version": versao, "changelog": texto})
        print("changelog publicado")
    print(f"pronto. Confira: https://www.nexusmods.com/{nf.GAME}/mods/{nf.MOD}?tab=files")


if __name__ == "__main__":
    main()
