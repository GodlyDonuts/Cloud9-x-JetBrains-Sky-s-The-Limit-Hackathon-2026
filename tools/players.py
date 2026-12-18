"""Rebuild the public player/role supplement from ChainCC's 2026 release."""
import argparse
import csv
from collections import defaultdict
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

SOURCE = "https://chaincc.lol/data/chaincc-players-2026.csv.gz"
RAW_SHA256 = "2f676860a732cab83c3fced536bfa8e6ae25d2da06cbfd5e0a6531828561887d"
EXPECTED = "a6725e9516e7086de7861bc8d851005ebe551692ee4344fef58b7651abb47a10"
DEST = Path(__file__).resolve().parents[1] / "metis" / "open"
ROLES = {"top": "Top", "jng": "Jungle", "mid": "Mid", "bot": "Bot", "sup": "Support"}
PICKS = {"first": (6,9,10,17,18), "second":(7,8,11,16,19)}


def extract(path, archive):
    by_id = defaultdict(list)
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["league"] == "LCS" and r["year"] == "2026":
                by_id[r["game_id"]].append(r)
    result = {}
    seen = set()
    for game in archive:
        minute = datetime.fromisoformat(game["at"])
        sides = {game["first"]:game["side"], game["second"]:"red" if game["side"]=="blue" else "blue"}
        teams = {game[k]:{game["actions"][j] for j in v} for k,v in PICKS.items()}
        expected = {(t,sides[t],c) for t,v in teams.items() for c in v}
        complete = [(game_id, rows) for game_id, rows in by_id.items()
                    if len(rows)==10 and {(x["team_name"],x["side"].lower(),x["champion"]) for x in rows}==expected
                    and all(abs((datetime.fromisoformat(x["date"]) - minute).total_seconds()) <= 300
                            and x["patch"]=="1"+game["patch"][1:] for x in rows)]
        if len(complete)!=1 or complete[0][0] in seen:
            raise ValueError("Missing, duplicate or ambiguous player join")
        key, rows=complete[0]
        seen.add(key)
        item={"ref":key}
        for team in teams:
            lineup={}
            for x in rows:
                if x["team_name"]!=team: continue
                role=ROLES[x["position"]]
                if role in lineup or not x["playername"]: raise ValueError("Incomplete player attribution")
                values = [int(float(x[k])) for k in ("csat10","csat15","goldat10","goldat15")]
                if not (0<=values[0]<=values[1] and 0<values[2]<=values[3]):
                    raise ValueError("Invalid resource time series")
                lineup[role]=[x["playername"],x["champion"],*values]
            if set(lineup)!=set(ROLES.values()) or len({v[0] for v in lineup.values()})!=5:
                raise ValueError("Ambiguous lineup")
            item[team]={role:lineup[role] for role in ROLES.values()}
        result[f"{game['series']}/{game['game']}"]=item
    return result


def rebuild(directory):
    if directory.resolve().is_relative_to(DEST.parents[1]):
        raise ValueError("Store public upstream inputs outside this repository.")
    directory.mkdir(parents=True,exist_ok=True)
    path=directory/"players.csv.gz"
    if not path.exists():
        with urlopen(SOURCE,timeout=90) as response:
            path.write_bytes(response.read(64_000_000))
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=RAW_SHA256:
        print("The living upstream file changed. Requiring identical joined facts.")
    archive=json.loads((DEST/"lcs.json").read_text(encoding="utf-8"))
    rows=extract(path, archive)
    payload="{\n"+",\n".join(json.dumps(k)+":"+json.dumps(v,separators=(",",":")) for k,v in rows.items())+"\n}\n"
    checksum=hashlib.sha256(payload.encode()).hexdigest()
    if EXPECTED and checksum!=EXPECTED:
        raise ValueError("Player supplement changed. Check the source and matching rules before replacing it.")
    (DEST/"players.json").write_bytes(payload.encode())
    print(f"{len(rows)} one-to-one player joins · {checksum}")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory",type=Path)
    rebuild(cli.parse_args().directory)
