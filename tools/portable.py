"""Assemble the opponent study into a single offline HTML file."""

import argparse
from base64 import b64encode
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import re
import zlib

from metis.assets import PUBLIC
from metis.catalog import CHAMPIONS
from metis.relay import Exercise, VARIANTS
from metis.relay_graph import FIRST
from metis.relay_view import (
    BAN_PREFERENCE,
    FOURTH_PREFERENCE,
    api,
    prefer,
    samples,
)
from tools.package import ROOT, SENSITIVE

WEB = ROOT / "metis" / "public"
PROGRAMS = {"tools/portable.mjs", "tools/portable-solver.mjs"}
ENTRY = "tools/portable.mjs"
IMPORT = re.compile(
    r"""^(import\s*\{[^{}]+?\}\s*from\s*['"])(\.[^'"]+)(['"])""", re.MULTILINE
)
MIME = {
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".woff2": "font/woff2",
    ".ttf": "font/ttf",
    ".svg": "image/svg+xml",
}
POLICY = (
    "default-src 'none'; img-src data: blob:; font-src data:; "
    "style-src 'unsafe-inline'; script-src data: 'unsafe-inline'; "
    "connect-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'"
)


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def freeze():
    desk = api({})
    current, past, _ = samples()
    cards = {
        p: {
            c: api({"player": p, "champion": c})
            for c in sorted(current[p].keys() | past[p].keys())
        }
        for p in current
    }
    variants = {key: rule for key, rule in VARIANTS.items()}
    variants.update(
        {
            "early|" + mid: replace(VARIANTS["early"], mid=mid)
            for mid, pivot in desk["pivots"].items()
            if pivot and mid != "Viktor"
        }
    )
    catalog = {}
    pool = []

    def intern(value):
        key = encode(value)
        if key not in catalog:
            catalog[key] = len(pool)
            pool.append(value)
        return catalog[key]

    studies = {}
    for key, rule in variants.items():
        study = Exercise(rule)
        board = dict(
            prefix=study.prefix,
            locks=sorted(study.locked),
            picks=study.picks,
            pools=study.pools,
            edits=study.edits,
        )
        # Export already validated and assigned route/enemy inputs. Preserve
        # insertion order for Python API tie-breaking and witness IDs.
        studies[key] = [
            intern(board),
            intern(study.free),
            {
                opener: intern(
                    [intern([r.pair, r.mode, r.seats, r.tags]) for r in routes]
                )
                for opener, routes in study.routes.items()
            },
            {
                third: intern(
                    [
                        [a, b, intern(ways), intern(study.enemy[third][a][b])]
                        for (a, b), ways in sorted(replies.items())
                    ]
                )
                for third, replies in study.replies.items()
            },
        ]
    return dict(
        rankings=BAN_PREFERENCE,
        fourthRank=FOURTH_PREFERENCE,
        desk=desk,
        cards=cards,
        pool=pool,
        studies=studies,
        champions=sorted(CHAMPIONS),
    )


def read_asset(name):
    if name not in PUBLIC or (WEB / name).resolve() != WEB / name:
        raise ValueError(f"Asset outside the public manifest: {name}")
    body = (WEB / name).read_bytes()
    if SENSITIVE.search(body):
        raise ValueError(f"Sensitive pattern in {name}")
    return body


def base64(body):
    return b64encode(body).decode("ascii")


def data_url(name):
    return f"data:{MIME[Path(name).suffix]};base64,{base64(read_asset(name))}"


def modules():
    """Embed ES modules without relying on file-origin CORS or a JS bundler."""
    table = {}

    def visit(name):
        alias = "metis:" + name
        if alias in table:
            return alias
        path = ROOT / name
        if name in PROGRAMS and path.resolve() == path:
            source = path.read_text(encoding="utf-8")
        elif path.is_relative_to(WEB) and path.suffix == ".js":
            source = read_asset(path.relative_to(WEB).as_posix()).decode()
        else:
            raise ValueError(f"Unknown program: {name}")
        table[alias] = None

        def link(match):
            target = (path.parent / match[2]).resolve().relative_to(ROOT)
            return match[1] + visit(target.as_posix()) + match[3]

        source = IMPORT.sub(link, source)
        if re.search(r"""(?:from\s*|import\s*\(?\s*)['"]\.""", source):
            raise ValueError(f"Unresolved browser dependency in {name}")
        if SENSITIVE.search(source.encode()):
            raise ValueError(f"Sensitive pattern in {name}")
        table[alias] = "data:text/javascript;base64," + base64(source.encode())
        return alias

    visit(ENTRY)
    return table


def portraits(study):
    """Include every portrait we can render, including Liquid's automatic replies.

    Arbitrary bans appear in the smaller portrait sheets. Only the turn-15
    diversion, third picks and finishers need a full splash.
    """
    names = set()
    pool = study["pool"]
    for board, _, routes, replies in study["studies"].values():
        names.update(routes)
        names.update(replies)
        for block in replies.values():
            for first, last, *_ in pool[block]:
                names.update((first, last))
        names.update(pool[board]["picks"]["F"])
        for ids in routes.values():
            for route in pool[ids]:
                names.update(pool[route][0])
    names.update(BAN_PREFERENCE[2])
    for key, graph in study["desk"]["graphs"].items():
        for edge in graph["edges"]:
            names.update(edge)
        branch = Exercise(VARIANTS[key]).branch("Taliyah", "Ezreal")
        policy = branch.policy()
        for name in graph["bans"]:
            holds = set(policy.options([FIRST, name]))
            eligible = [n for n in graph["bans"] if n != name]
            breaks = [n for n in eligible if n not in holds]
            names.add(prefer(breaks or eligible, BAN_PREFERENCE[2]))
    return names


def illustrations(study):
    gallery = json.loads(
        read_asset("riot/gallery.js").decode().split("export const gallery = ", 1)[1]
    )
    names = {
        "mark.svg",
        "astrolabe.webp",
        "board.webp",
        "survey.webp",
        "riot/map11.png",
        *(f"riot/champion{i}.png" for i in range(6)),
        *("riot/" + gallery[n] for n in portraits(study)),
    }
    return {
        name: (MIME[Path(name).suffix], base64(read_asset(name)))
        for name in sorted(names)
    }


def styles(document):
    def inline(match):
        name = match[1]
        if name.startswith("#"):
            return match[0]
        if name == "survey.webp":
            return "var(--relief-image)"
        return f"url({data_url(name)})"

    result = []
    for name in re.findall(r'<link rel="stylesheet" href="([^"]+)">', document):
        if name.startswith("relay") or name in (
            "style.css",
            "atelier.css",
            "print.css",
        ):
            css = read_asset(name).decode()
            result.append(re.sub(r"url\(([^()]+)\)", inline, css))
    return "\n".join(result)


def licenses():
    return {
        "Match sources and licenses": (ROOT / "metis/open/NOTICE.md").read_text(
            encoding="utf-8"
        ),
        **{
            Path(name).stem: read_asset(name).decode()
            for name in sorted(PUBLIC)
            if name.startswith("fonts/") and name.endswith("-OFL.txt")
        },
    }


def build():
    # Use the same heading, landmarks, links and disclaimer as the research lab.
    document = read_asset("index.html").decode()
    header, tail = document.split('  <link rel="icon"', 1)
    body = tail.split("<body>", 1)[1].split('<script type="module"', 1)[0]
    body = re.sub(r"    <nav\b.*?</button>", "", body, count=1, flags=re.DOTALL)
    if "<nav" in body or 'data-do="about"' in body or "All studies" not in body:
        raise ValueError("Review the navigation in the portable edition.")
    body = body.replace("All studies", "Field guide")
    mark = data_url("mark.svg")
    body = body.replace('src="mark.svg"', f'src="{mark}"')
    header = header.replace("Match study", "The missing ban")
    study = freeze()
    art = illustrations(study)

    def element(key, content):
        raw = content.replace("<", r"\u003c")
        if SENSITIVE.search(raw.encode()):
            raise ValueError(f"Sensitive pattern in {key}")
        return f'<script type="application/json" id="{key}">{raw}</script>'

    payload = encode(study).encode()
    if SENSITIVE.search(payload):
        raise ValueError("Sensitive pattern in solver inputs")
    compressed = base64(zlib.compress(payload, 9))
    result = f"""{header}
  <meta http-equiv="Content-Security-Policy" content="{POLICY}">
  <meta name="referrer" content="no-referrer">
  <link rel="icon" href="{mark}">
  <style>{styles(document)}</style>
  <script type="importmap">{encode({"imports": modules()})}</script>
</head>
<body data-room="relay">{body}
<noscript>Open this file in a current browser with JavaScript enabled.</noscript>
{element("licenses", encode(licenses()))}
{element("study", compressed)}
{element("illustrations", encode(art))}
<script type="module">import 'metis:{ENTRY}'</script>
</body>
</html>
"""
    return result.encode()


def write(output):
    if output.suffix.lower() != ".html":
        raise ValueError("Choose an .html file for the portable edition.")
    body = build()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(body)
    print(f"{output} · {len(body):,} bytes · sha256 {hashlib.sha256(body).hexdigest()}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "output", type=Path, nargs="?", default=ROOT / "artifacts/METIS.html"
    )
    write(cli.parse_args().output)
