"""shields.io 배지 URL을 저장소 안의 SVG 파일로 바꾼다.

GitHub의 camo 프록시가 shields.io 응답을 기다리다 504를 내는 문제를 피하기 위해,
배지 SVG를 assets/badges/ 에 내려받고 README가 그 파일을 가리키게 한다.
"""
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
OUT = ROOT / "assets" / "badges"
OUT.mkdir(parents=True, exist_ok=True)

text = README.read_text(encoding="utf-8")

# ![alt](https://img.shields.io/...) 또는 <img src="https://img.shields.io/...">
pat = re.compile(r'!\[([^\]]*)\]\((https://img\.shields\.io/[^)\s]+)\)')

def slug(alt: str, url: str, n: int) -> str:
    base = re.sub(r"[^A-Za-z0-9]+", "-", alt).strip("-").lower() or f"badge-{n}"
    return base

seen = {}
def repl(m: re.Match) -> str:
    alt, url = m.group(1), m.group(2)
    n = len(seen) + 1
    name = slug(alt, url, n)
    if name in seen and seen[name] != url:
        name = f"{name}-{n}"
    seen[name] = url
    path = OUT / f"{name}.svg"
    if not path.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        if not data.lstrip().startswith(b"<svg"):
            print("NOT SVG:", url, file=sys.stderr)
            return m.group(0)
        path.write_bytes(data)
        print("saved", path.relative_to(ROOT), len(data))
    return f"![{alt}](assets/badges/{name}.svg)"

new = pat.sub(repl, text)
README.write_text(new, encoding="utf-8", newline="\n")
print("replaced", len(seen), "badges")
print("remaining shields urls:", len(re.findall(r"img\.shields\.io", new)))
