#!/usr/bin/env python3
"""package_component.py — Package the shadow component as shadow.zip for the 4D dependency manager.

The 4D dependency manager expects a zip whose single top-level entry is the
component package folder, named <name>.4dbase (no manifest.json, no other
top-level files):

    shadow.zip
      └── shadow.4dbase/
          └── Contents/
              ├── Info.plist
              ├── Project/
              │   ├── shadow.4DProject
              │   └── Sources/ ...
              ├── Resources/
              │   ├── bin/macOS/shadow-cli, bin/Windows/shadow-cli.exe, *.manifest.json
              │   ├── en.lproj/syntaxEN.json
              │   └── licenses/LICENSE.txt
              └── Documentation/Classes/Generator.md

Usage:
    python3 scripts/package_component.py [--output PATH] [--no-binary]

Options:
    --output PATH    Output zip path (default: dist/shadow.zip)
    --no-binary      Skip binary inclusion (for testing structure without binaries)
"""

import argparse
import hashlib
import json
import os
import shutil
import stat
import sys
import zipfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPONENT_DIR = os.path.join(REPO_ROOT, "component", "shadow")
PACKAGE_DIR_NAME = "shadow.4dbase"
DIST_DIR = os.path.join(REPO_ROOT, "dist")


def compute_sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_component():
    """Verify all required component files exist."""
    required = [
        "Project/shadow.4DProject",
        "Project/Sources/settings.4DSettings",
        "Project/Sources/catalog.4DCatalog",
        "Project/Sources/folders.json",
        "Project/Sources/Classes/Generator.4dm",
        "Project/Sources/Classes/_CLI.4dm",
        "Project/Sources/Classes/_Process.4dm",
        "Project/Sources/Methods/_CaptureError.4dm",
        "Project/Sources/dependencies.json",
        "Documentation/Classes/Generator.md",
        "Resources/en.lproj/syntaxEN.json",
        "Resources/logo.png",
        "Resources/logo.svg",
    ]

    missing = []
    for rel in required:
        path = os.path.join(COMPONENT_DIR, rel)
        if not os.path.isfile(path):
            missing.append(rel)

    if missing:
        print("ERROR: Missing required component files:")
        for m in missing:
            print(f"  - {m}")
        return False

    print("  [OK] All required component files present")
    return True


def check_binaries():
    """Check if CLI binaries are present in Resources/bin/."""
    bin_dir = os.path.join(COMPONENT_DIR, "Resources", "bin")
    binaries = {}

    macos_bin = os.path.join(bin_dir, "macOS", "shadow-cli")
    if os.path.isfile(macos_bin):
        binaries["macos"] = macos_bin
        print(f"  [OK] macOS binary present ({os.path.getsize(macos_bin)} bytes)")
    else:
        print("  [WARN] macOS binary not found — run ci_config.py assemble first")

    windows_bin = os.path.join(bin_dir, "Windows", "shadow-cli.exe")
    if os.path.isfile(windows_bin):
        binaries["windows"] = windows_bin
        print(f"  [OK] Windows binary present ({os.path.getsize(windows_bin)} bytes)")
    else:
        print("  [INFO] Windows binary not found (will be included if available)")

    return binaries


def build_manifest():
    """Build the dependency manager manifest.json."""
    # Read component metadata from template.json (the .4DProject is only an
    # anchor file and carries no version/namespace fields).
    template_path = os.path.join(REPO_ROOT, "template.json")
    with open(template_path) as f:
        template = json.load(f)

    manifest = {
        "name": template.get("name", "shadow"),
        "version": template.get("version", "0.0.0"),
        "namespace": template.get("namespace", "Shadow"),
        "description": "Image shadow generator — Rust CLI wrapped as a 4D component",
        "license": "MIT",
        "repository": "https://github.com/miyako/shadow.git",
        "dependencies": [],
    }
    return manifest


def package(output_path, include_binary=True):
    """Create shadow.zip."""
    print("=== Packaging shadow component ===")

    # Validate structure
    if not validate_component():
        sys.exit(1)

    # Check binaries
    binaries = {}
    if include_binary:
        binaries = check_binaries()

    # Build manifest
    manifest = build_manifest()
    print(f"  [OK] Manifest: {manifest['name']} v{manifest['version']}")

    # Create output directory
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    # Remove existing zip
    if os.path.isfile(output_path):
        os.remove(output_path)

    # Create zip
    print(f"\n=== Creating {output_path} ===")

    file_count = 0
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        # Explicit directory records are required by the compiled-component loader.
        directories = {PACKAGE_DIR_NAME + "/", PACKAGE_DIR_NAME + "/Contents/"}
        for root, dirs, files in os.walk(COMPONENT_DIR):
            for dirname in dirs:
                path = os.path.join(root, dirname)
                relative = os.path.relpath(path, COMPONENT_DIR).replace(os.sep, "/")
                directories.add(PACKAGE_DIR_NAME + "/Contents/" + relative + "/")
        for name in sorted(directories):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = (stat.S_IFDIR | 0o755) << 16
            zf.writestr(info, b"")
        for root, dirs, files in os.walk(COMPONENT_DIR):
            for fname in sorted(files):
                fpath = os.path.join(root, fname)
                # Skip .DS_Store and other junk
                if fname.startswith("."):
                    continue
                # Archive path: shadow.4dbase/Contents/<path relative to component dir>
                arcname = PACKAGE_DIR_NAME + "/Contents/" + os.path.relpath(fpath, COMPONENT_DIR).replace(os.sep, "/")
                zf.write(fpath, arcname)
                file_count += 1
                size = os.path.getsize(fpath)
                print(f"  + {arcname} ({size} bytes)")
        info_path = os.path.join(REPO_ROOT, "Info.plist")
        if not os.path.isfile(info_path):
            raise RuntimeError("root Info.plist is required")
        zf.write(info_path, PACKAGE_DIR_NAME + "/Contents/Info.plist")
        file_count += 1

    # Compute zip SHA256
    zip_sha = compute_sha256(output_path)
    zip_size = os.path.getsize(output_path)

    print(f"\n=== Package complete ===")
    print(f"  Files:      {file_count}")
    print(f"  Size:       {zip_size:,} bytes ({zip_size / 1024 / 1024:.1f} MB)")
    print(f"  SHA256:     {zip_sha}")
    print(f"  Output:     {output_path}")

    # Write checksum file alongside
    checksum_path = output_path + ".sha256"
    with open(checksum_path, "w") as f:
        f.write(f"{zip_sha}  {os.path.basename(output_path)}\n")
    print(f"  Checksum:   {checksum_path}")

    return output_path


def main():
    parser = argparse.ArgumentParser(description="Package shadow component as shadow.zip")
    parser.add_argument("--output", default=os.path.join(DIST_DIR, "shadow.zip"),
                        help="Output zip path (default: dist/shadow.zip)")
    parser.add_argument("--no-binary", action="store_true",
                        help="Skip binary inclusion (structure-only test)")
    args = parser.parse_args()

    package(args.output, include_binary=not args.no_binary)


if __name__ == "__main__":
    main()
