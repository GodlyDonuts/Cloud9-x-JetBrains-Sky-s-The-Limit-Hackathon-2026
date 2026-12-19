"""Build a portable judge ZIP from a single commit and verify its contents."""

import argparse
import ast
import hashlib
import io
from pathlib import Path, PurePosixPath
import re
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
ROOT_FILES = {
    "README.md",
    "run.py",
    "LICENSE",
    "LICENSE.md",
    "metis/open/lcs.json",
    "metis/open/playoffs.json",
    "metis/open/players.json",
    "metis/open/morgan.json",
    "metis/open/liquid-window.json",
    "metis/open/relay-evaluation.json",
    "metis/open/earlier-roles.json",
    "metis/open/roster-window.json",
    "metis/open/last-seats.json",
    "metis/open/first-contact.json",
    "metis/open/closing-weights.json",
    "metis/open/closing-forecasts.json",
    "metis/open/closing-results.json",
    "metis/open/closing-margins.json",
    "metis/open/closing-history.json",
    "metis/open/closing-lcs.json",
    "metis/open/first-pair-weights.json",
    "metis/open/challenge-forecasts.json",
    "metis/open/challenge-results.json",
    "metis/open/challenge-seats.json",
    "metis/open/challenge-margins.json",
    "metis/open/release-weights.json",
    "metis/open/releases.json",
    "metis/open/release-inputs.json",
    "metis/open/NOTICE.md",
    "docs/figures/pairs.png",
    "docs/figures/pycharm.png",
    "docs/figures/reuse.png",
    "docs/figures/decision.png",
    "docs/figures/ocean.png",
    "tools/demo.json",
    "tools/narrate.mjs",
    "tools/inspection.xml",
    "tools/portable.mjs",
    "tools/portable-solver.mjs",
    "tools/verify_portable.mjs",
    "tools/verify_pressure.mjs",
    "tools/verify_fifth.mjs",
    "tools/Reuse.kt",
    "tools/ReuseTest.kt",
    "tools/verify_pin.mjs",
}
REQUIRED = (ROOT_FILES - {"LICENSE.md"}) | {
    "metis/assets.py",
    "metis/server.py",
    "metis/public/index.html",
    "metis/public/app.js",
}
SENSITIVE = re.compile(rb"RGAPI-[0-9a-f-]{30,}|-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----", re.I)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def public(source):
    # Use the release manifest from the same commit even in a dirty checkout.
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(n, ast.Name) and n.id == "PUBLIC" for n in node.targets
        ):
            items = ast.literal_eval(node.value)
            if not isinstance(items, set) or not all(
                isinstance(n, str)
                and re.fullmatch(r"[a-zA-Z0-9_./-]+", n)
                and not n.startswith("/")
                and ".." not in PurePosixPath(n).parts
                for n in items
            ):
                raise ValueError("Invalid public asset manifest")
            return {"metis/public/" + n for n in items}
    raise ValueError("Missing public asset manifest")


def selected(names, assets):
    approved = sorted(
        name
        for name in names
        if name in ROOT_FILES
        or name in assets
        or re.fullmatch(r"(?:metis|tests|tools)/[a-z0-9_]+\.py|docs/[A-Z_]+\.md", name)
    )
    missing = (REQUIRED | assets) - set(approved)
    if missing:
        raise ValueError(f"Missing files in commit: {sorted(missing)}")
    return approved


def make_archive(files):
    stream = io.BytesIO()
    digests = []
    with ZipFile(stream, "w") as archive:

        def put(name, body):
            # Fixed permissions, timestamps and ordering, independent of host.
            item = ZipInfo("metis-lab/" + name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, body, compress_type=ZIP_DEFLATED, compresslevel=9)

        for name in sorted(files):
            content = files[name]
            if SENSITIVE.search(content):
                raise ValueError(f"Sensitive pattern in {name}")
            put(name, content)
            digests.append(f"{hashlib.sha256(content).hexdigest()}  {name}\n")
        put("SHA256SUMS", "".join(digests).encode())
    data = stream.getvalue()
    with ZipFile(io.BytesIO(data)) as archive:
        if archive.testzip() or len(archive.namelist()) != len(files) + 1:
            raise ValueError("ZIP integrity check failed")
    return data


def batch_files(revision, names):
    """Read only the selected commit blobs. Consume by byte size, even for images."""
    queries = b"".join(f"{revision}:{name}\n".encode() for name in names)
    output = subprocess.check_output(
        ["git", "cat-file", "--batch"], cwd=ROOT, input=queries
    )
    return read_batch(names, io.BytesIO(output))


def read_batch(names, data):
    files = {}
    for name in names:
        fields = data.readline().split()
        if len(fields) != 3 or fields[1] != b"blob" or not fields[2].isdigit():
            raise ValueError(f"Missing file in commit: {name}")
        size = int(fields[2])
        body = data.read(size)
        if len(body) != size or data.read(1) != b"\n":
            raise ValueError(f"Incomplete file in commit: {name}")
        files[name] = body
    if data.read(1):
        raise ValueError("Unexpected bytes in committed file batch")
    return files


def pack(output):
    if output.suffix.lower() != ".zip":
        raise ValueError("Choose a .zip output path.")
    rev = git("rev-parse", "HEAD").decode().strip()
    source = git("show", f"{rev}:metis/assets.py")
    names = git("ls-tree", "-r", "--name-only", rev).decode().splitlines()
    included = selected(names, public(source))
    binary = make_archive(batch_files(rev, included))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(binary)
    print(
        f"{rev[:10]} · {len(included)} files plus manifest · sha256 {hashlib.sha256(binary).hexdigest()}"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    pack(cli.parse_args().output)
