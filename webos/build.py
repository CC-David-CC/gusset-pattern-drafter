"""Build the browser distribution from the selected Git tree."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve()
if out.exists() or out.is_relative_to(root):
    raise SystemExit("Choose a new directory outside the source tree.")


def git(*args):
    return subprocess.check_output(["git", "-C", root, *args])


commit = git("rev-parse", "HEAD").decode().strip()
files = []


def put(name, data):
    destination = out / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    files.append(dict(path=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))


def source(name):
    return git("show", commit + ":" + name)


notices = ["LICENSE", "ATTRIBUTION.md", "THIRD-PARTY-NOTICES.md", "TRADEMARKS.md"]
for name in notices:
    put("legal/" + name, source(name))
put("index.mjs", source("webos/app.mjs"))
put("native/compact.css", source("webos/compact.css"))
for item in git("ls-tree", "-r", "--name-only", commit, "drafter").decode().splitlines():
    name = item.removeprefix("drafter/")
    if name.startswith(("assets/brand/", "tests/")) or name == "splash.html":
        continue
    data = source(item)
    if name == "config.js":
        config = data.decode()
        for field in ("feedbackUrl", "downloadUrl"):
            config, count = re.subn(rf'({field}: )"[^"]+"', r'\1""', config)
            if count != 1:
                raise ValueError("Review the hosted configuration for " + field)
        data = config.encode()
    if name == "pattern-drafter.html":
        name = "index.html"
        html = data.decode().replace("Gusset – Pattern Drafter", "Sewing Pattern Drafter")
        html = re.sub(r'<link rel="icon"[^>]*>', '', html)
        html = re.sub(r'<div id="splash".*?</script>', '', html, flags=re.S)
        html = '<!doctype html><html data-editor="sewing-pattern-drafter">\n' + html
        html = html.replace('<style>', '<script src="scoped-editor-storage.js"></script>\n<style>', 1)
        html = html.replace('</style>', '</style>\n<link rel="stylesheet" href="compact.css">', 1)
        html = html.replace('data-m="file">File</span>', 'data-m="file">File</span><button id="workspace-inspector" aria-expanded="false">Inspector</button>')
        data = html.encode()
    if name == "pattern-drafter.js":
        js = data.decode().replace('const APP_LONG = "Gusset – Pattern Drafter"', 'const APP_LONG = "Sewing Pattern Drafter"')
        js = re.sub(r"const BRAND_(MARK|WORD) = [^\n]*;", r'const BRAND_\1 = "";', js)
        js = js.replace('const BACKRONYM = "Garment Utility for Sewing, Simulation &amp; Engineering Tools";',
                        '''const BACKRONYM = '<a href="../legal/source.zip" download>Corresponding source</a>';''')
        data = js.encode()
    put("native/" + name, data)
# Archive all browser source and packaging inputs, excluding the reserved artwork.
put("legal/source.zip", git("archive", "--format=zip", commit, "drafter", "webos",
                            *notices, ":(exclude)drafter/assets/brand/*", ":(exclude)drafter/splash.html"))
receipt = {"schema":"webos-component-build/1", "component":"sewing-pattern-drafter",
           "sourceCommit":commit, "sourceTree":git("rev-parse", commit + "^{tree}").decode().strip(), "files":files}
(out / "component-build.json").write_text(json.dumps(receipt, indent=2) + "\n")
