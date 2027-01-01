#!/usr/bin/env python3
"""Bump every shadow component version surface from the root Info.plist.

The release workflow calls this with --mode patch/minor/major. An explicit
--version is retained for review tooling. No tag or release is created here.
"""
import argparse
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
PLIST = "Info.plist"
LITERAL_FILES = (
    "template.json",
    "package.json",
    "cli/src/protocol.rs",
    "cli/src/main.rs",
    "tests/cli-contract.json",
    "tests/host/contract.json",
    "tests/host/Project/Sources/Methods/Smoke.4dm",
    "component/shadow/Documentation/Classes/Generator.md",
)
CORE = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", re.ASCII)


def next_version(version, mode):
    if mode not in {"patch", "minor", "major"}:
        raise ValueError("mode must be patch, minor or major")
    if not isinstance(version, str) or not CORE.fullmatch(version):
        raise ValueError("mode bump requires a stable numeric major.minor.patch version")
    major, minor, patch = map(int, version.split("."))
    if mode == "major":
        return f"{major + 1}.0.0"
    if mode == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def validate_version(version):
    if not isinstance(version, str) or not CORE.fullmatch(version):
        raise ValueError("version must be prefix-free numeric major.minor.patch")
    return version


def read_plist_version(root):
    path = Path(root) / PLIST
    if not path.is_file() or path.is_symlink():
        raise ValueError("root Info.plist must be a regular file")
    info = plistlib.loads(path.read_bytes())
    if not isinstance(info, dict):
        raise ValueError("Info.plist must contain a dictionary")
    version = info.get("CFBundleShortVersionString")
    if version != info.get("CFBundleVersion"):
        raise ValueError("Info.plist version keys must match")
    return validate_version(version)


def write_plist_version(root, version):
    path = Path(root) / PLIST
    info = plistlib.loads(path.read_bytes())
    info["CFBundleShortVersionString"] = version
    info["CFBundleVersion"] = version
    path.write_bytes(plistlib.dumps(info, sort_keys=False))


def require_main(env):
    if (env.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or env.get("GITHUB_REF") != "refs/heads/main"):
        raise ValueError("bump and release must be dispatched on main")


def ensure_available(root, repository, version):
    """Fail closed if either a tag or a release already occupies the version."""
    for resource in ("git/ref/tags/", "releases/tags/"):
        result = subprocess.run(
            ["gh", "api", "--include", f"repos/{repository}/{resource}{version}"],
            cwd=root, capture_output=True, text=True, check=False,
        )
        status = re.match(r"HTTP/[0-9.]+ ([0-9]{3})[ \r\n]", result.stdout)
        if status and status[1] == "200" and result.returncode == 0:
            raise ValueError("tag or GitHub release already exists: " + version)
        if not (status and status[1] == "404" and result.returncode == 1):
            raise ValueError("cannot establish release availability: "
                             + (result.stderr.strip() or result.stdout))


def rewrite(path, transform):
    text = path.read_text(encoding="utf-8")
    updated = transform(text)
    if updated == text:
        raise ValueError(f"no version surface updated in {path}")
    path.write_text(updated, encoding="utf-8")


def bump(root, version=None, mode=None, env=None, check_available=True):
    root = Path(root).resolve()
    env = os.environ if env is None else env
    require_main(env)
    if (version is None) == (mode is None):
        raise ValueError("select exactly one of version or mode")
    current = read_plist_version(root)
    for name in ("template.json", "package.json"):
        if json.loads((root / name).read_text(encoding="utf-8"))["version"] != current:
            raise ValueError(f"{name} does not match Info.plist")
    if mode is not None:
        version = next_version(current, mode)
    version = validate_version(version)
    if tuple(map(int, version.split("."))) <= tuple(map(int, current.split("."))):
        raise ValueError("new version must be greater than " + current)
    repository = env.get("GITHUB_REPOSITORY", "miyako/shadow")
    if check_available:
        ensure_available(root, repository, version)

    rewrite(root / "cli/Cargo.toml",
            lambda text: re.sub(r'(?m)^version = "[^"]*"', f'version = "{version}"', text, count=1))

    def update_lock(text):
        match = re.search(r'(\[\[package\]\]\nname = "shadow-cli"\nversion = ")[^"]*(")', text)
        if not match:
            raise ValueError("shadow-cli package block not found in cli/Cargo.lock")
        return text[:match.start()] + match.group(1) + version + match.group(2) + text[match.end():]

    rewrite(root / "cli/Cargo.lock", update_lock)
    for name in LITERAL_FILES:
        path = root / name
        rewrite(path, lambda text, old=current: text.replace(old, version))
    write_plist_version(root, version)

    stale = []
    for name in (*LITERAL_FILES, "cli/Cargo.toml", "cli/Cargo.lock"):
        if current in (root / name).read_text(encoding="utf-8"):
            stale.append(name)
    if stale:
        raise ValueError("stale version remains in: " + ", ".join(stale))
    return version


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--version")
    parser.add_argument("--mode", choices=("patch", "minor", "major"))
    parser.add_argument("--skip-availability-check", action="store_true",
                        help="local fixture use only; never use for a release dispatch")
    args = parser.parse_args()
    try:
        version = bump(args.root, version=args.version, mode=args.mode,
                       check_available=not args.skip_availability_check)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f"version bump failed: {error}\n")
    print("Version set to", version)


if __name__ == "__main__":
    main()
