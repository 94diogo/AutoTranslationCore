"""Add one new main file to the Auto Translation Core Nexus page (mod 205544) (API v3). The page already has files.

Uploads releases/<version>/upload/<zip> and creates a main file with the description from the given text file.
The page's own version is not changed (update_mod_version is False).

The API key comes from the user environment variable NEXUS_API_KEY. Without --go it only prints what it would do.

    python tools/nexus_file.py --zip "<path>" --name "Plugin Auto Translator - German" --version 1.1.0 --desc "<txt>"
    (add --go to send)
"""
import base64, hashlib, json, os, sys, time, urllib.error, urllib.request

API = "https://api.nexusmods.com/v3"
GAME = "skyrimspecialedition"
MOD = "205544"
UA = "AutoTranslationCore-file/1.0"


def call(method, path, key, body=None):
    headers = {"Accept": "application/json", "User-Agent": UA, "apikey": key}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(API + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {path}: HTTP {e.code}\n{e.read().decode(errors='replace')[:2000]}")


def upload_multipart(key, path):
    """Files of 100 MiB or more: multipart upload (Amazon S3 style), as the API spec describes."""
    size = os.path.getsize(path)
    fname = os.path.basename(path)
    u = call("POST", "/uploads/multipart", key, {"size_bytes": size, "filename": fname})["data"]
    part = int(u["part_size_bytes"])
    urls = u["part_presigned_urls"]
    if len(urls) * part < size:
        sys.exit(f"not enough part URLs: {len(urls)} x {part} < {size}")
    etags = []
    with open(path, "rb") as f:
        for n, url in enumerate(urls, start=1):
            chunk = f.read(part)
            if not chunk:
                break
            req = urllib.request.Request(url, data=chunk, method="PUT", headers={
                "Content-Length": str(len(chunk)), "Content-Type": "application/octet-stream"})
            try:
                with urllib.request.urlopen(req, timeout=900) as r:
                    etag = r.headers.get("ETag", "").strip('"')
                    if not etag:
                        sys.exit(f"  part {n}: no ETag returned")
                    etags.append((n, etag))
                    print(f"  part {n}/{len(urls)}: HTTP {r.status}")
            except urllib.error.HTTPError as e:
                sys.exit(f"  part {n}: HTTP {e.code} " + e.read().decode(errors="replace")[:1000])
    xml = "<CompleteMultipartUpload>" + "".join(
        f"<Part><PartNumber>{n}</PartNumber><ETag>{e}</ETag></Part>" for n, e in etags) + "</CompleteMultipartUpload>"
    req = urllib.request.Request(u["complete_presigned_url"], data=xml.encode(), method="POST",
                                 headers={"Content-Type": "application/xml"})
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            print(f"  complete: HTTP {r.status}")
    except urllib.error.HTTPError as e:
        sys.exit(f"  complete: HTTP {e.code} " + e.read().decode(errors="replace")[:1000])
    call("POST", f"/uploads/{u['id']}/finalise", key)
    for _ in range(120):
        state = call("GET", f"/uploads/{u['id']}", key)["data"]["state"]
        if state == "available":
            return u["id"]
        time.sleep(5)
    sys.exit(f"upload {u['id']} not available after 10 min (state {state})")


def upload(key, path):
    if os.path.getsize(path) >= 100 * 1024 * 1024:
        return upload_multipart(key, path)
    blob = open(path, "rb").read()
    md5 = hashlib.md5(blob)
    fname = os.path.basename(path)
    u = call("POST", "/uploads", key, {"size_bytes": len(blob), "filename": fname, "md5": md5.hexdigest()})["data"]
    put = urllib.request.Request(u["presigned_url"], data=blob, method="PUT", headers={
        "Content-Disposition": f'attachment; filename="{fname}"',
        "Content-MD5": base64.b64encode(md5.digest()).decode(),
        "Content-Length": str(len(blob)),
        "Content-Type": "application/octet-stream",
    })
    try:
        with urllib.request.urlopen(put, timeout=900) as r:
            print(f"  PUT {fname}: HTTP {r.status}")
    except urllib.error.HTTPError as e:
        sys.exit(f"  PUT {fname}: HTTP {e.code} " + e.read().decode(errors="replace")[:2000])
    call("POST", f"/uploads/{u['id']}/finalise", key)
    for _ in range(120):
        state = call("GET", f"/uploads/{u['id']}", key)["data"]["state"]
        if state == "available":
            return u["id"]
        time.sleep(5)
    sys.exit(f"upload {u['id']} not available after 10 min (state {state})")


def arg(name):
    i = sys.argv.index(name)
    return sys.argv[i + 1]


def main():
    zip_path, name, version, desc_path = arg("--zip"), arg("--name"), arg("--version"), arg("--desc")
    go = "--go" in sys.argv
    key = os.environ.get("NEXUS_API_KEY", "")
    if not key:
        sys.exit("NEXUS_API_KEY is not set")
    desc = open(desc_path, encoding="utf-8").read().strip()
    mod = call("GET", f"/games/{GAME}/mods/{MOD}", key)["data"]
    existing = [f.get("name") for f in call("GET", f"/mods/{mod['id']}/files", key)["data"]["mod_files"]]
    print(f"mod: {mod.get('name')} (id {mod['id']}), files on page: {existing}")
    print(f"new file: {name} | version {version} | {os.path.basename(zip_path)} ({os.path.getsize(zip_path)} bytes)")
    print(f"file description: {len(desc)} chars; page version not changed")
    if name in existing:
        sys.exit("a file with this name already exists on the page")
    if not go:
        print("dry run: nothing sent. Add --go to send.")
        return
    uid = upload(key, zip_path)
    r = call("POST", "/mod-files", key, {
        "upload_id": uid, "mod_id": mod["id"], "name": name, "version": version,
        "description": desc, "file_category": "main", "update_mod_version": False,
    })
    print(f"file created: {name} -> {r.get('data', {}).get('id')}")


if __name__ == "__main__":
    main()
