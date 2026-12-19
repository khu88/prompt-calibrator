"""Build the portable skill ZIP from a fixed list of working-tree files."""
import argparse
import io
import json
import os
import re
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NAME = "prompt-calibrator"
SKILL_FILES = (
    "SKILL.md",
    "references/brief-template.md",
    "references/examples.md",
    "references/gap-checklist.md",
    "references/question-design.md",
)


def reject_links(path):
    for part in (*reversed(path.parents), path):
        if part.is_symlink():
            raise ValueError(f"Refusing symbolic link: {part}")


def read_source(path):
    reject_links(path)
    if not path.is_file():
        raise ValueError(f"Expected a regular file: {path}")
    return path.read_bytes()


def build_archive():
    sources = [(name, ROOT / "skills" / NAME / name) for name in SKILL_FILES]
    sources.append(("LICENSE", ROOT / "LICENSE"))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, path in sources:
            # Fixed timestamp, Unix permissions and stored bytes avoid host metadata.
            entry = zipfile.ZipInfo(f"{NAME}/{name}", (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, read_source(path))
    return buffer.getvalue()


def package(output):
    if output is None:
        manifest = json.loads(read_source(ROOT / ".claude-plugin" / "plugin.json"))
        version = manifest.get("version") if isinstance(manifest, dict) else None
        if not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+_-]*", version):
            raise ValueError("Missing or unsafe plugin version")
        output = ROOT / "dist" / f"{NAME}-{version}.zip"

    reject_links(output)
    data = build_archive()
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        stream = output.open("xb")
    except FileExistsError:
        reject_links(output)
        if not (output.is_file() and output.stat().st_size == len(data) and output.read_bytes() == data):
            raise ValueError(f"{output} already exists with different contents. Choose another --output.")
        return output

    # Only remove the file we created, even if the path changed during a failed write.
    created = None
    try:
        with stream:
            created = os.fstat(stream.fileno())
            if stream.write(data) != len(data):
                raise OSError("Incomplete ZIP write")
    except BaseException:
        try:
            if created is not None and os.path.samestat(created, output.lstat()):
                output.unlink()
        except FileNotFoundError:
            pass
        raise
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="ZIP path (default: dist/prompt-calibrator-VERSION.zip)")
    try:
        print(package(parser.parse_args().output))
    except (OSError, ValueError) as error:
        parser.error(str(error))
