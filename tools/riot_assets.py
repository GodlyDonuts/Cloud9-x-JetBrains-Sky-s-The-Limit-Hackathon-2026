"""Verify and index unmodified Data Dragon static art used by the local UI.

Uses the public CDN only if --fetch is specified. No API key or player data.
Before distribution see Riot developer requirements and metis/open/NOTICE.md.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from metis.catalog import CHAMPIONS  # noqa: E402

MAP = "16.11.1"
ART = "16.24.1"
FILES = {
    "16.11.1.png": (
        f"{MAP}/img/map/map11.png",
        "d5cdcf93ee285cb6887648468063105002d669f5e005a6691b763ade61fb74ce",
    ),
    "champs.json": (
        f"{ART}/data/en_US/champion.json",
        "c47e02b044da40345fe32c66333c1784fc0c6a7ac95e114a70ef732f3ee9f540",
    ),
}
for i, digest in enumerate(
    (
        "a878620e5e95f10060d2aae2e28f2e70e109c1a77cbac3eb7af207ab23ed7e44",
        "2ebf8e73fb497a9f418e1e517112969967109d0463e82b35396f01c267f7af0c",
        "8cbfaefde2b6c1f4e54fcd54cd0174525e60e2f914b112a23a6f7e5a3cf3cc06",
        "d4b5a64205c541693dd8d14ef1cf12fa410ea4c71267f9eefd8ec797a62a6435",
        "1bff6d703f2de921fb554a04e6ae7dc67e262b1996013c2732d71b2cbf72f9ac",
        "8f8c5b90feaa583b3c75f338c12dd900790332607392e456bf92b4649c20ff20",
    )
):
    FILES[f"champion{i}.png"] = (f"{ART}/img/sprite/champion{i}.png", digest)


# Unmodified loading portraits for scouting and the tied-role studies.
STUDIES = {
    "Ahri": ("Ahri_0.jpg", "e5934d486f45e7a0cdefdd16aec31ff52ba6172996b3d316229986b0c7c4595a"),
    "Aurora": ("Aurora_0.jpg", "a478223220be861aa1ea72824bb62740863c07ec751ddaeb6fdf401d62c69064"),
    "Bard": ("Bard_0.jpg", "7d3250e1d5bf1408ad35a137dbff14baef0ea8ba446f6280828988f3145052f2"),
    "Camille": ("Camille_0.jpg", "ec9f2926fa2c18edcfe303c7eac625f8467134d19ede7868c56adaa6808b0bce"),
    "Cassiopeia": (
        "Cassiopeia_0.jpg",
        "8997329ada1303aa3e58c8bb07c6637371dedc1b878dbdb5f80f0d367d2d5078",
    ),
    "Jayce": ("Jayce_0.jpg", "0dd5e5fa272d76df9f21cc3a051c8a2f58c29744db651c13980d48df9c47adcc"),
    "Jhin": ("Jhin_0.jpg", "e08617483fc8fa29412733fa3456280bd651a47682917e5e92b68702042f8612"),
    "Kalista": ("Kalista_0.jpg", "a8e91691dd4ed5dadeb0e1760ef272a05baaa3d970c9268c2cf8172df9807001"),
    "Lee Sin": ("LeeSin_0.jpg", "c16689dda60145af1849c8a4934d719de76cdede8d85afdf264e18255f113bf0"),
    "Leona": ("Leona_0.jpg", "612ee39a584a862502a0c314578d71c51cd05b593a7f79c984f65b2c12c5ee60"),
    "Locke": ("Locke_0.jpg", "371cf51366290ec9a1318de4095c3fd457158e5a0b24bdc3af4040fc9b2c9e57"),
    "Milio": ("Milio_0.jpg", "734527827bb6011e05b8ffc1df651aee29a86e133d2dbfc448acbd9dc2600426"),
    "Naafiri": ("Naafiri_0.jpg", "13efd338e6ef49ee85b6810d19abfac8a5f011887997bd29774d564ff770bbea"),
    "Nocturne": ("Nocturne_0.jpg", "79d5a37b4957162329f71936d3d2ab211ec23c6529313f4a0febde0065cba233"),
    "Olaf": ("Olaf_0.jpg", "e8a56828ecbdd08c26fe5a30a2caaabd47bcdab1d5d4a60fe22b3296836aacb6"),
    "Ornn": ("Ornn_0.jpg", "99614ba0b62f61e10d0b1ad92fec36d995a2e3e0846283cf8d8f061c1afb0921"),
    "Renata Glasc": ("Renata_0.jpg", "ed870d9a3e3f599cc4d1c6f5130b047b459742176036770ebef9961d011866d4"),
    "Renekton": ("Renekton_0.jpg", "31fcd4865735bc1cba5cb840ff834a7893898198bc932767da88fa71216d7b0d"),
    "Seraphine": ("Seraphine_0.jpg", "e8e70ab8305f8dda6de97df3e36b9dbfc6f8d40a38f4c2720a1c503b9344e3a5"),
    "Skarner": ("Skarner_0.jpg", "204628b29773717a1f51e52a388618bf32dff2c1cfb0e47b2375431fd5c22d06"),
    "Syndra": ("Syndra_0.jpg", "9b48c1135ac9bccb38bddd98566c3be67039b2de193339a5a820df3c204d06b2"),
    "Yorick": ("Yorick_0.jpg", "c7ea9b808e75e51676f5dea5abcc9674b7ec49d1e4143d49afff5813b14ec506"),
    "Ziggs": ("Ziggs_0.jpg", "41b46d4a4a1b5f5ddaa04f49ffb18764ecd9156c7e31091a2593f77a7bfe7956"),
}

for name, digest in STUDIES.values():
    FILES[name] = (f"img/champion/loading/{name}", digest)


def build(cache, fetch, check):
    if cache.resolve().is_relative_to(ROOT):
        raise ValueError("Choose a cache outside this project")
    cache.mkdir(exist_ok=True, parents=True)
    output = ROOT / "metis/public/riot"
    files = {}
    for name, (uri, digest) in FILES.items():
        p = cache / name
        if not p.exists() and fetch:
            with urlopen("https://ddragon.leagueoflegends.com/cdn/" + uri, timeout=30) as f:
                content = f.read(4_000_000)
            if hashlib.sha256(content).hexdigest() != digest:
                raise ValueError(f"Unexpected content at {uri}")
            with p.open("xb") as stream:
                stream.write(content)
        data = p.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Mismatched {name}")
        if name == "champs.json":
            refs = {}
            for c in json.loads(data)["data"].values():
                a = c["image"]
                if a["w"] != 48 or a["h"] != 48 or a["sprite"] not in FILES:
                    raise ValueError("Unexpected sprite layout")
                refs[c["name"]] = [int(a["sprite"][8]), a["x"] // 48, a["y"] // 48]
            if set(refs) != set(CHAMPIONS):
                raise ValueError("Unknown portrait")
            files["index.js"] = (
                "// Display coordinates from Riot Data Dragon "
                + ART
                + ". See tools/riot_assets.py.\n"
                + "export const plates = "
                + json.dumps(refs, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
                + "\n"
            ).encode()
        else:
            files["map11.png" if name == MAP + ".png" else name] = data
    files["studies.js"] = (
        "// Unmodified Data Dragon art · see tools/riot_assets.py.\nexport const studies = "
        + json.dumps({name: row[0] for name, row in STUDIES.items()}, separators=(",", ":"))
        + "\n"
    ).encode()
    output.mkdir(exist_ok=True)
    for name, data in files.items():
        if check:
            if (output / name).read_bytes() != data:
                raise ValueError(f"Changed file {name}")
        else:
            (output / name).write_bytes(data)
    print(f"Verified {len(CHAMPIONS)} portraits, {len(STUDIES)} loading portraits and map 11")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--fetch", action="store_true")
    cli.add_argument("--check", action="store_true")
    a = cli.parse_args()
    build(a.directory, a.fetch, a.check)
