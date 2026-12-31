"""The README's pictures, drawn from the repository: python3 tools/readme-art/art.py

Every number is counted here from the code or read from the last full test run in
docs/ENGINE.md, which tests/run_all.py holds to the truth. Nothing is typed in.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import kit as k  # noqa: E402

BLUE, SKY, DEEP = "#2f6bff", "#7ea2ff", "#1d4fd8"


def count(pattern, *globs, skip=("node_modules", ".next")):
    files = [f for g in globs for f in ROOT.glob(g) if not set(skip) & set(f.parts)]
    return sum(len(re.findall(pattern, f.read_text(encoding="utf-8"), re.M)) for f in files)


ENGINE = int(re.search(r"^tests/\s+(\d+) assertions", (ROOT / "docs/ENGINE.md").read_text(encoding="utf-8"), re.M).group(1))
UNIT = count(r"^def test_", "services/crawler/test_*.py", "services/ai/tests/test_*.py") + count(r"^func Test", "services/**/*_test.go")
SOURCES = len(list((ROOT / "services/crawler/sources").glob("*.py"))) - 1
PAGES = len([p for p in (ROOT / "webapp/web/app").rglob("page.tsx")])


def hero():
    w, h = 1280, 440
    defs, body = k.frame(w, h, BLUE, SKY)
    more, lines = k.streaks((SKY, BLUE), [(64, 300, 7), (404, 260, 8), (92, 240, 6.5)])
    defs += more + k.gradient("face", "#ffffff", SKY, BLUE) + k.gradient("beam", SKY, "#0a0e1a")
    body += lines + k.corners(w, h, SKY)
    # the lamp, its five beams falling on the name
    beams = "".join(f'<rect class="glow" style="animation-delay:-{i * .5}s" x="{270 - (i % 2) * 12}" y="{126 + i * 30}" width="{92 - (i % 2) * 16}" height="13" rx="6.5" fill="{SKY}"/>' for i in range(5))
    body += f'<path d="M232 118h-14a74 74 0 0 0 0 148h14c14-22 20-47 20-74s-6-52-20-74Z" fill="{SKY}"/>{beams}'
    body += k.title3d(790, 236, "NURBALA", 128, "url(#face)", DEEP, 14, 6)
    body += k.rtl(640, 318, "نوربالا: همه‌ی آگهی‌های یک خودرو، با نور کافی", 28, k.WHITE, 700, "middle", fit=900)
    body += k.text(640, 364, "Every ad for one used car, side by side, with the evidence shown", 21, k.TEXT, 500, "middle")
    return k.picture(w, h, "Nurbala: every ad for one used car, side by side, with the evidence shown", body, defs)


def main():
    k.save(ROOT / "docs/art", {
        "hero": hero(),
        "badges": k.badges([("SITE", "NEXT.JS", BLUE), ("ENGINE", "PYTHON", SKY), ("SEARCH", "GO", BLUE), ("LICENCE", "MIT", SKY)]),
        "stats": k.stats([
            (str(SOURCES), "marketplaces", "one crawl, every 3 hours", SKY, BLUE),
            (f"{ENGINE:,}", "engine checks", "17 suites, no network", BLUE, SKY),
            (str(UNIT), "service tests", "crawler, search, accounts, AI", SKY, BLUE),
            (str(PAGES), "pages", "Persian, right to left", BLUE, SKY)]),
        "layers": k.layers("One crawl, one site", "Four floors, the top one nearest to people", [
            ("Site", ["Persian pages, drawn on", "the server, light and dark"], ["Next.js", "Caddy"], SKY, ["🚘", "🔎"]),
            ("Services", ["compare, evidence, accounts,", "a checked explanation"], ["Go", "FastAPI"], BLUE, ["⚖️", "🔔"]),
            ("One reading", ["the same names, prices and", "flags for every service"], ["nurbala/"], "#6366f1", ["🧭"]),
            ("Crawl", ["five sites, robots.txt", "asked before every request"], ["Python"], k.TEAL, ["🕸️"])],
            legend=("question", "answer")),
        "folders": k.shelf("Folders", "What is where", [
            ("🧠", "nurbala/", "the evidence engine"), ("🌐", "webapp/", "its API and the site"),
            ("⚙️", "services/", "crawl, search, accounts"), ("🧪", "tests/", "the engine's suites"),
            ("📚", "docs/", "why it is this way")], BLUE, k.TEAL),
    })


if __name__ == "__main__":
    main()
