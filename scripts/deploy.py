#!/usr/bin/env python3
"""Deploy dist/ to Cloudflare Pages project 'museklubas' (Direct Upload)
through the Muse Cloudflare connector (`/opt/hatch/bin/cloudflare execute`).

Usage: python3 scripts/deploy.py   (run after `npm run build`)
Flow: upload-token -> POST /pages/assets/upload (JWT) -> upsert-hashes ->
POST deployments with manifest. Hash = sha256(base64+ext)[:32] (32 hex chars,
as required; blake3 formula is only a dedup recommendation).
"""
import base64
import hashlib
import json
import mimetypes
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
PROJECT = "museklubas"

EXTRA_TYPES = {".txt": "text/plain", ".xml": "application/xml",
               ".svg": "image/svg+xml", ".css": "text/css",
               ".html": "text/html", ".js": "text/javascript"}


def main():
    files = []
    for dirpath, _dirs, names in os.walk(DIST):
        for name in sorted(names):
            full = os.path.join(dirpath, name)
            rel = "/" + os.path.relpath(full, DIST).replace(os.sep, "/")
            data = open(full, "rb").read()
            b64 = base64.b64encode(data).decode()
            ext = name.rsplit(".", 1)[-1] if "." in name else ""
            h = hashlib.sha256((b64 + ext).encode()).hexdigest()[:32]
            ctype = EXTRA_TYPES.get("." + ext) or mimetypes.guess_type(name)[0] \
                or "application/octet-stream"
            files.append({"path": rel, "hash": h, "b64": b64, "type": ctype})
    if not files:
        sys.exit("dist/ tuščias — pirma npm run build")
    manifest = {f["path"]: f["hash"] for f in files}
    payload = [{"key": f["hash"], "value": f["b64"], "base64": True,
                "metadata": {"contentType": f["type"]}} for f in files]
    print(f"{len(files)} failų, manifest paruoštas")

    def run_js(js):
        args = json.dumps({"code": js})
        assert len(args) < 120_000, len(args)
        r = subprocess.run(
            ["/opt/hatch/bin/cloudflare", "execute", "--arguments-json", args],
            capture_output=True, text=True, timeout=600)
        print(r.stdout[:6000])
        if r.stderr:
            print("STDERR:", r.stderr[:2000], file=sys.stderr)
        if r.returncode != 0:
            sys.exit(r.returncode)
        return r.stdout

    # Upload assets in batches (single CLI argument is capped ~128 KB).
    batches, cur, size = [], [], 0
    for item in payload:
        n = len(item["value"]) + 200
        if cur and size + n > 70_000:
            batches.append(cur); cur, size = [], 0
        cur.append(item); size += n
    if cur:
        batches.append(cur)
    print(f"{len(batches)} įkėlimo dalys")
    for i, batch in enumerate(batches, 1):
        print(f"-- dalis {i}/{len(batches)} ({len(batch)} failai)")
        run_js("""
async () => {
  const payload = %s;
  const tok = await cloudflare.request({method:'GET',
    path:`/accounts/${accountId}/pages/projects/%s/upload-token`});
  const jwt = tok.result.jwt;
  const up = await fetch('https://api.cloudflare.com/client/v4/pages/assets/upload', {
    method:'POST',
    headers:{'Authorization':'Bearer '+jwt,'Content-Type':'application/json'},
    body: JSON.stringify(payload)});
  const upJson = await up.json();
  return {stage:'upload', status:up.status, success:upJson.success,
    result:upJson.result, errors:upJson.errors};
}
""" % (json.dumps(batch), PROJECT))

    run_js("""
async () => {
  const manifest = %s;
  const tok = await cloudflare.request({method:'GET',
    path:`/accounts/${accountId}/pages/projects/%s/upload-token`});
  const jwt = tok.result.jwt;
  const ups = await fetch('https://api.cloudflare.com/client/v4/pages/assets/upsert-hashes', {
    method:'POST',
    headers:{'Authorization':'Bearer '+jwt,'Content-Type':'application/json'},
    body: JSON.stringify({hashes: Object.values(manifest)})});
  const upsJson = await ups.json();
  const form = new FormData();
  form.append('manifest', JSON.stringify(manifest));
  form.append('branch', 'main');
  const dep = await cloudflare.request({method:'POST',
    path:`/accounts/${accountId}/pages/projects/%s/deployments`, body: form});
  return {upsert: upsJson.success,
    deployment: dep.result && {id: dep.result.id, url: dep.result.url,
      environment: dep.result.environment,
      stage: dep.result.latest_stage && dep.result.latest_stage.status}};
}
""" % (json.dumps(manifest), PROJECT, PROJECT))


if __name__ == "__main__":
    main()
