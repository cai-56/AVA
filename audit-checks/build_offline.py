"""Package the three interactions in one HTML file with no external runtime."""

import base64
import hashlib
import html
import re
import sys
from pathlib import Path
from zipfile import ZipFile

SITE = "https://cai-56.github.io/AVA/"
DOCS = Path(__file__).resolve().parents[1] / "docs"


def b64(data):
    return base64.b64encode(data).decode("ascii")


def build():
    page = (DOCS / "index.html").read_text(encoding="utf-8")
    styles = (DOCS / "style.css").read_text(encoding="utf-8")
    page, count = re.subn(r'<link rel="stylesheet" href="\./style.css[^"]*">',
                          lambda _: f"<style>{styles}</style>", page)
    if count != 1:
        raise ValueError("Expected one stylesheet")
    pattern = r' *<script defer src="\./([a-z]+\.js)(?:\?[^"]*)?"></script>\n'
    scripts = re.findall(pattern, page)
    if scripts != ["records.js", "claim.js", "app.js"]:
        raise ValueError(f"Review changed script list: {scripts}")
    page = re.sub(pattern, "", page)
    code = "\n".join((DOCS / name).read_text(encoding="utf-8") for name in scripts)
    code = code.replace("'./demo.html'", f"'{SITE}demo.html'")
    if "</script" in code.lower() or "</style" in styles.lower():
        raise ValueError("Unsafe inline asset")
    digest = b64(hashlib.sha256(code.encode("utf-8")).digest())
    page = page.replace("default-src 'self'; script-src 'self'", f"default-src 'none'; script-src 'sha256-{digest}'")
    page = page.replace("</body>", f"<script>{code}</script>\n</body>")
    page = page.replace('href="./"', 'href="#compare"')
    page = re.sub(r'<a id="portable" [^>]*>[^<]*</a>',
                  f'<a id="portable" href="{SITE}">离线版 · 打开在线演示</a>', page)
    sql = b64((DOCS / "aggregate.sql").read_bytes())
    page = page.replace('href="./aggregate.sql" download',
                        f'href="data:text/plain;base64,{sql}" download="aggregate.sql"')
    page = page.replace('href="./demo.html"', f'href="{SITE}demo.html"')
    bundle = DOCS / "paper-citation-audit-676a7f2.zip"
    with ZipFile(bundle) as archive:
        license_text = archive.read("paper-citation-audit/LICENSE").decode("utf-8")
    page = page.replace(f'href="./{bundle.name}"', f'href="{SITE}{bundle.name}"')
    page = page.replace('<summary>原始数据、署名与使用范围</summary>',
                        '<summary>原始数据、署名与使用范围</summary>'
                        '<p>三个互动和汇总 SQL 可离线使用。原文、代码仓库、完整案例包和原版热力图需联网。</p>')
    page = page.replace("</main>", f"<details><summary>MIT License</summary><pre>{html.escape(license_text)}</pre></details>\n</main>")
    if 'href="./' in page or '<script defer' in page or f"'sha256-{digest}'" not in page:
        raise ValueError("Offline dependencies changed")
    return page.encode("utf-8")


if __name__ == "__main__":
    Path(sys.argv[1]).write_bytes(build())
