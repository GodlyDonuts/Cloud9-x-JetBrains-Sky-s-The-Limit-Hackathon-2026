"""Assemble a private handoff from the reviewed release outputs only.

Run python3 -m tools.judging_kit after the steps in docs/SUBMISSION.md.
Never copy the workspace or recursively collect uploads.
"""

from hashlib import sha256
from io import BytesIO
import json
import subprocess
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

from tools.package import (
    ROOT,
    SENSITIVE,
    batch_files,
    git,
    make_archive,
    public,
    selected,
)
from tools.verify_portable import embedded

STILLS = (
    "cover",
    "video-cover",
    "01-four",
    "02-one-game",
    "03-five",
    "04-replacements",
    "05-opposite-results",
    "06-river",
    "07-practice",
)
INTRO = """MĒTIS   /   The fifth pair
League of Legends   /   Category 2   /   Private review build

Extract the folder first. Open METIS.html in a current desktop browser.
No installation, login or network connection is needed. The first load may
take a few seconds. Source links require an internet connection.

Play the opponent
   Take Gnar → Check the archive → Allow Skarner. Try banning him yourself.

Prepare Cloud9
   Add a fifth → Swap pair. Try another assignment or restore Jayce + Wukong.
   Compare both games → Reveal games → On the Rift. Reverse who starts.
   Select Plan practice to record trials and print your own coach sheet.

Try to break the result
   Change a pick or ban. Toggle Annie follows only. Try Lillia with four
   assignments. Require precedent and raise the floor by one game.

The public games are recorded evidence. The roster exercise is a model.
A covered draft is no guarantee of a successful fight. Export your practice
journal before reloading the page. Sessions are local to the tab.

Also included
   metis-walkthrough.mp4 and .srt    English film with synthetic narration
   metis-evidence-brief.pdf          One-page argument and match references
   metis-fifth-sheet.pdf             Printable matched trial proposal
   press/                            Two cover images and seven application stills
   metis-lab.zip                     Full research lab, instructions and tests

For the full application, extract metis-lab.zip, open its metis-lab folder
and run python3 run.py (Windows: py -3 run.py). Use Python 3.10 or later.
See README.md, docs/FIFTH.md and docs/DEMO.md in the source package.
The field guide and metis/open/NOTICE.md contain sources and credits.

Private distribution only. The release checklist is in docs/SUBMISSION.md.
Source snapshot {revision}
"""


def check_inputs(folder):
    revision = git("rev-parse", "HEAD").decode().strip()
    available = git("ls-tree", "-r", "--name-only", revision).decode().splitlines()
    allowed = public(git("show", f"{revision}:metis/assets.py"))
    source = batch_files(revision, selected(available, allowed))
    source_zip = make_archive(source)
    if (folder / "metis-lab.zip").read_bytes() != source_zip:
        raise ValueError("Rebuild the source ZIP from the intended commit.")
    if any((ROOT / k).read_bytes() != v for k, v in source.items()):
        raise ValueError("Release inputs differ from the committed source.")
    html = folder / "METIS.html"
    embedded(html)
    cues = json.loads(source["tools/demo.json"])
    captions = (folder / "metis-walkthrough.srt").read_text(encoding="utf-8")
    blocks = captions.strip().split("\n\n")
    rendered = [" ".join(b.splitlines()[2:]) for b in blocks]
    if rendered != [c["caption"] for c in cues]:
        raise ValueError("Rebuild the English captions.")
    movie = folder / "metis-walkthrough.mp4"
    seconds = float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                movie,
            ]
        )
    )
    if not 0 < seconds <= 180:
        raise ValueError("The exported movie must be at most three minutes.")
    pdf = ROOT / "output/pdf/metis-fifth-sheet.pdf"
    brief = ROOT / "output/pdf/metis-evidence-brief.pdf"
    paths = [html, brief, pdf, movie, folder / "metis-walkthrough.srt"]
    files = {p.name: p.read_bytes() for p in paths}
    files["metis-lab.zip"] = source_zip
    files["START-HERE.txt"] = INTRO.format(revision=revision).encode()
    for name in STILLS:
        key = "press/" + name + ".png"
        files[key] = (folder / key).read_bytes()
    return files


def assemble(files):
    manifest = []
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:

        def put(name, body):
            info = ZipInfo("METIS/" + name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            method = (
                ZIP_STORED if name.endswith((".zip", ".png", ".mp4")) else ZIP_DEFLATED
            )
            archive.writestr(info, body, compress_type=method)

        for key, body in sorted(files.items()):
            if not body or SENSITIVE.search(body):
                raise ValueError(f"Check contents of {key}")
            put(key, body)
            manifest.append(f"{sha256(body).hexdigest()}  {key}\n")
        put("SHA256SUMS", "".join(manifest).encode())
    with ZipFile(stream) as archive:
        if archive.testzip():
            raise ValueError("Corrupt release archive")
    return stream.getvalue()


if __name__ == "__main__":
    directory = ROOT / "artifacts"
    data = assemble(check_inputs(directory))
    target = directory / "METIS-Judging-Kit.zip"
    target.write_bytes(data)
    print(f"{target.name} · {len(data):,} bytes · SHA-256 {sha256(data).hexdigest()}")
