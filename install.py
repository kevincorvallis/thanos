#!/usr/bin/env python3
"""Install or remove the local Thanos files without changing Cursor or accounts."""

import argparse
import datetime
import os
from pathlib import Path
import shutil
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
PAYLOAD = (
    "bin/cross-review",
    "skills/thanos/SKILL.md",
    "skills/thanos/agents/openai.yaml",
    "skills/thanos/references/modes.md",
)


def destination(relative):
    if relative.startswith("bin/"):
        return Path.home() / relative
    codex_home = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).expanduser()
    return codex_home / relative


def same_file(source, target):
    return not target.is_symlink() and target.is_file() and source.read_bytes() == target.read_bytes()


def validate_target(target):
    # Do not follow installed skill/file symlinks into an unrelated checkout.
    if target.is_symlink():
        raise RuntimeError("Refusing a symbolic-link target: " + str(target))
    if target.exists() and not target.is_file():
        raise RuntimeError("Expected a file at: " + str(target))
    for parent in target.parents:
        if parent.exists() and not parent.is_dir():
            raise RuntimeError("Expected a directory at: " + str(parent))
    runner = destination("bin/cross-review")
    managed_root = runner.parent if target == runner else destination("skills/thanos/SKILL.md").parent
    for directory in (managed_root, *target.relative_to(managed_root).parents):
        candidate = directory if directory.is_absolute() else managed_root / directory
        if candidate.is_symlink():
            raise RuntimeError("Refusing a symbolic-link installation directory: " + str(candidate))


def install(replace):
    pending = []
    for relative in PAYLOAD:
        source, target = ROOT / relative, destination(relative)
        if not source.is_file():
            raise RuntimeError("Package file is missing: " + relative)
        validate_target(target)
        identical = same_file(source, target)
        if identical and (source.name != "cross-review" or os.access(target, os.X_OK)):
            continue
        if target.exists() and not identical and not replace:
            raise RuntimeError("Different file already exists: " + str(target) +
                               ". Use --replace to back it up before installing.")
        pending.append((relative, source, target))

    # Preflight every target before making changes.
    backup = None
    if any(target.exists() for _, _, target in pending):
        base = Path.home() / ".local/state/thanos/backups"
        base.mkdir(parents=True, exist_ok=True, mode=0o700)
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ-")
        backup = Path(tempfile.mkdtemp(prefix=stamp, dir=base))
        for relative, _, target in pending:
            if target.exists():
                saved = backup / relative
                saved.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                shutil.copy2(target, saved)

    for _, source, target in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(prefix=".thanos-", dir=target.parent)
        os.close(descriptor)
        try:
            shutil.copyfile(source, temporary)
            os.chmod(temporary, 0o755 if source.name == "cross-review" else 0o644)
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    print("Installed Thanos." if pending else "Thanos is already up to date.")
    if backup:
        print("Previous files backed up to " + str(backup))
    print("Runner: " + str(destination("bin/cross-review")))
    print("Skill: " + str(destination("skills/thanos/SKILL.md").parent))
    return 0


def uninstall():
    retained = []
    for relative in PAYLOAD:
        source, target = ROOT / relative, destination(relative)
        if not target.exists() and not target.is_symlink():
            continue
        try:
            validate_target(target)
        except RuntimeError:
            retained.append(target)
            continue
        if same_file(source, target):
            target.unlink()
        else:
            retained.append(target)
    skill = destination("skills/thanos/SKILL.md").parent
    directories = () if skill.is_symlink() else (skill / "agents", skill / "references", skill)
    for directory in directories:
        try:
            directory.rmdir()
        except OSError:
            pass
    print("Removed matching Thanos files; review artifacts and backups were preserved.")
    for target in retained:
        print("Kept modified or linked file: " + str(target))
    return 1 if retained else 0


def main():
    if sys.version_info < (3, 9):
        raise RuntimeError("Python 3.9 or later is required.")
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--replace", action="store_true", help="Back up and replace different package files")
    action.add_argument("--uninstall", action="store_true", help="Remove only files matching this release")
    args = parser.parse_args()
    return uninstall() if args.uninstall else install(args.replace)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError) as error:
        print("thanos: " + str(error), file=sys.stderr)
        sys.exit(1)
