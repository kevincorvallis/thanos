#!/usr/bin/env python3
"""Build a Thanos source ZIP from an explicit public-file allowlist."""

import argparse
import hashlib
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "README.md", "NOTICE.md", "LICENSE-MIT.txt", "VERSION", ".gitignore",
    "install.py", "bin/cross-review", "scripts/package.py",
    "skills/thanos/SKILL.md", "skills/thanos/agents/openai.yaml",
    "skills/thanos/references/modes.md", "tests/test_cross_review.py",
    "tests/test_install.py", ".github/workflows/check.yml",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Directory for ZIP and checksum")
    args = parser.parse_args()
    version = (ROOT / "VERSION").read_text().strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[a-z0-9.-]+)?", version):
        raise ValueError("Invalid package version")
    for relative in FILES:
        path = ROOT / relative
        if path.is_symlink() or not path.is_file():
            raise ValueError("Missing or linked package file: " + relative)
    args.output.mkdir(parents=True, exist_ok=True)
    name = "thanos-" + version
    archive = args.output / (name + ".zip")
    if archive.exists():
        raise FileExistsError("Refusing to overwrite an existing release: " + str(archive))
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as bundle:
        for relative in FILES:
            path = ROOT / relative
            info = zipfile.ZipInfo(name + "/" + relative, date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if relative in ("bin/cross-review", "install.py", "scripts/package.py") else 0o100644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            bundle.writestr(info, path.read_bytes())
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum_path = args.output / (name + ".sha256")
    checksum_path.write_text(checksum + "  " + archive.name + "\n")
    print(archive)
    print(checksum_path)


if __name__ == "__main__":
    main()
