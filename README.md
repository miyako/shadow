# shadow

**Generate shadow effects for images** — a fast, self-contained Rust CLI, also packaged as a 4D component.

[English](README.md) · [日本語](README.ja.md) · [Français](README.fr.md)

---

![Drop shadow](docs/images/drop.png)

## What it does

`shadow-cli` takes an image with an alpha channel and produces a shadow behind it — the kind of depth
cue you see under buttons, cards, icons, and floating panels.

Six shadow styles are available:

| Type | Description |
|------|-------------|
| `drop` | The classic elevation shadow — offset, blurred, composited beneath the object |
| `contact` | Tight ground shadow for an object resting on a surface |
| `curved` | Object lifting or curling away from a surface along one edge |
| `long` | Dramatic directional shadow cast at a fixed angle |
| `perspective` | Shadow projected onto a ground plane from a virtual light source |
| `inner` | Inset shadow — darkens the inside edge of the shape |

All six are built from the same foundation: extract the image's alpha channel to obtain a silhouette,
then transform, blur, and colour it.

## Examples

### Drop

A soft shadow offset down and to the right, as if lit from the upper left.

```bash
shadow-cli generate --input icon.png --output icon_shadowed.png \
  --type drop --blur 12 --opacity 0.4 --offset-x 8 --offset-y 8
```

![Drop shadow](docs/images/drop.png)

### Contact

A tight shadow hugging the base of the object — useful for grounding UI elements.

```bash
shadow-cli generate --input icon.png --output contact.png \
  --type contact --blur 6 --opacity 0.5
```

![Contact shadow](docs/images/contact.png)

### Curved

The object appears to lift off the surface, with the shadow curving away beneath it.

```bash
shadow-cli generate --input icon.png --output curved.png \
  --type curved --edge bottom --curve-depth 25 --blur 4 --opacity 0.4
```

![Curved shadow](docs/images/curved.png)

### Long

An elongated shadow sweeping across the canvas at 45°.

```bash
shadow-cli generate --input icon.png --output long.png \
  --type long --angle 45 --fade linear --opacity 0.3
```

![Long shadow](docs/images/long.png)

### Perspective

A shadow cast onto a ground plane, stretched away from a virtual light source.

```bash
shadow-cli generate --input icon.png --output perspective.png \
  --type perspective --light-x=-1 --light-y=-1 --light-z=30 --blur 6 --opacity 0.4
```

![Perspective shadow](docs/images/perspective.png)

### Inner

An inset shadow that darkens the inside of the shape's edge — the classic "pressed button" look.

```bash
shadow-cli generate --input icon.png --output inner.png \
  --type inner --blur 10 --opacity 0.6 --offset-x 4 --offset-y 4
```

![Inner shadow](docs/images/inner.png)

## Installation

### Download a release

Grab the archive for your platform from [GitHub Releases](https://github.com/miyako/shadow/releases):

| Platform | Asset |
|----------|-------|
| macOS (Apple Silicon + Intel) | `shadow-cli-macos-universal.zip` |
| Windows x64 | `shadow-cli-windows-x64.zip` |

macOS binaries are code-signed with a Developer ID and notarized by Apple, so Gatekeeper will not
warn you.

```bash
unzip shadow-cli-macos-universal.zip
chmod +x shadow-cli
sudo mv shadow-cli /usr/local/bin/
```

### Build from source

Requires Rust 1.99 or newer.

```bash
git clone https://github.com/miyako/shadow.git
cd shadow/cli
cargo build --release
# binary at cli/target/release/shadow-cli
```

### Windows signing canary (maintainers)

`.github/workflows/windows-signing.yml` is a separate manual, main-only pilot.
It builds the raw `shadow-cli.exe` without OIDC, uploads it as
`windows-unsigned-<run-id>-<attempt>`, and passes the upload action's artifact ID
and SHA-256 digest to the pinned central reusable workflow at
`028cdff436eed9bdd930d255b6127f078afef37f`. It does not create or replace a
release.

The central service returns `windows-signed-<run-id>-<attempt>` with
`original/shadow-cli.exe`, `signed/shadow-cli.exe`, and `evidence.json`. A
nonpublishing verification job checks the returned artifact ID/digest, exact file
layout, run/workflow provenance, original and signed hashes, and the centrally
verified publisher, certificate profile, and timestamp evidence. Run this pilot
and inspect its signed artifact before any release dispatch.

`Build & Release` also calls the same central workflow after building its raw
Windows executable. It packages only the verified `signed/shadow-cli.exe` into
both `shadow.zip` and `shadow-cli-windows-x64.zip`, alongside the signing evidence
and SHA-256. A metadata/evidence verifier checks the central artifact ID and
digest, exact caller/run/policy, preserved unsigned hash, signed hash, publisher,
profile EKU, and signer/timestamp roots before component assembly or release.
Any missing or mismatched signing output fails the dependency chain, so the
release job cannot run with an unsigned Windows binary.

`Build & Release` pins the same central workflow and packages only the verified
`signed/shadow-cli.exe` into `shadow.zip` and `shadow-cli-windows-x64.zip`, with
signing evidence and SHA-256. Its `publish-release` input defaults to `false`:
that run builds, signs, verifies, and uploads the artifacts without publishing a
GitHub Release. To publish, first review the canary, then run this workflow with
`publish-release` disabled and inspect both packaged artifacts. Only after that
nonpublishing integration run is approved should a separate dispatch enable
`publish-release` and supply the intended tag and prerelease setting.

**Activation gates:** central follow-up
[PR #2](https://github.com/miyako/4d-windows-signing/pull/2) is still open. It
proposes retaining the exact canary caller and adding only
`miyako/shadow/.github/workflows/build.yml@refs/heads/main`, for
`workflow_dispatch`, immutable repository/owner IDs, and `shadow-cli.exe`.
That policy entry is not active until reviewed and merged. The old central
workflow SHA cannot authorize this additional caller; both Shadow workflows and
the Entra FIC must pin
`miyako/4d-windows-signing/.github/workflows/sign-windows.yml@028cdff436eed9bdd930d255b6127f078afef37f`.

Confirm the flexible Entra FIC on the separate central signing identity before
activation. If it needs to be created or updated, its claims must match exactly:

```text
claims['sub'] eq 'repo:miyako@1725068/shadow@1463546635:environment:windows-signing' and claims['repository_id'] eq '1463546635' and claims['repository_owner_id'] eq '1725068' and claims['job_workflow_ref'] eq 'miyako/4d-windows-signing/.github/workflows/sign-windows.yml@028cdff436eed9bdd930d255b6127f078afef37f'
```

Do not add wildcards, trust direct workflows, or change the unrelated Docling
identity. Shadow's `windows-signing` environment was absent at the last check;
create it with required reviewers before any signing run. No environment secrets
are required. The central policy and evidence pin the approved publisher,
certificate profile, and signer/timestamp roots; do not replace them with
unverified values.

The macOS notarization job also fails closed if any existing signing/notarization
secret is absent. It uses `APPLE_DEVELOPER_ID_CERTIFICATE`,
`APPLE_DEVELOPER_ID_CERTIFICATE_PASSWORD`, `NOTARYTOOL_APPLE_ID`,
`NOTARYTOOL_TEAM_ID`, and `NOTARYTOOL_PASSWORD`, derives the Developer ID
identity from the imported certificate, then verifies, notarizes, and staples
the binary before packaging.

After those gates are satisfied, first dispatch and verify the nonpublishing
**Windows signing canary** from `main`. Then run **Build & Release** once with
`publish-release` disabled and review its signed artifacts. Only after both
reviews should a separate dispatch enable `publish-release` and provide the
intended tag and prerelease setting. The direct-login prototype
`.github/workflows/sign-windows-pilot.yml` remains paused and must not be enabled
or dispatched. Prepared workflow code is not evidence that an executable has
been signed.

### Use as a 4D component

`component/shadow/` is a real 4D component that wraps `shadow-cli`: the host
calls `cs.Shadow.Generator` and the component launches the bundled executable
as a separate process through `4D.SystemWorker`. Install it through the 4D
Dependency manager or by copying the component into the host's `Components/`
folder; the CLI ships inside the component under `Resources/bin/`.

Host code uses the `Shadow` namespace; component-internal code uses
`cs.Generator`. The public class is **`Generator`** with six methods:
`generate`, `shadowOnly`, `generatePicture`, `shadowOnlyPicture`, `version`
and `capabilities`. Full API reference:
[Documentation/Classes/Generator.md](component/shadow/Documentation/Classes/Generator.md)
(helpers: [_CLI](component/shadow/Documentation/Classes/_CLI.md),
[_Process](component/shadow/Documentation/Classes/_Process.md)).

#### Working host sample

```4d
var $tool : cs.Shadow.Generator
var $target : Text
var $result : Object
$target:="macOS-universal"
If (Is Windows)
  $target:="Windows-x64"
End if
$tool:=cs.Shadow.Generator.new($target)

// File in, file out — soft drop shadow
$result:=$tool.generate( \
  Folder(fk resources folder).file("icon.png"); \
  Folder(fk temporary folder).file("icon_shadowed.png"); \
  New object("type"; "drop"; "blur"; 12; "opacity"; 0.4; "offset-x"; 8; "offset-y"; 8))
If ($result.ok)
  ALERT("Shadow written: "+String($result.value.width)+"x"+String($result.value.height))
Else
  ALERT($result.error.code+": "+$result.error.message)
End if

// Picture in, picture out — no files to manage
$result:=$tool.generatePicture($myPicture; New object("type"; "inner"; "blur"; 10))
If ($result.ok)
  // $result.value.picture is a 4D.Picture ready to display
End if
```

Inputs accept `4D.File`, Text path, `4D.Picture` or `Blob`; outputs accept
`4D.File` or Text path. Picture methods stage temporary PNG files internally
and always clean them up. Calls are synchronous with a 30-second timeout.
Success returns `{ok:true, value:{...}}`; failures return
`{ok:false, error:{code,message}}` where `code` is the CLI's own `E_ARGS`,
`E_IO` or `E_RUNTIME`, or a component-level code such as `invalid_argument`,
`missing_executable` or `invalid_protocol`.

```4d
// Introspection
$tool.version()       // bundled CLI version and protocol
$tool.capabilities()  // supported shadow types and parameters
```

## Usage

```
shadow-cli <COMMAND>

Commands:
  generate     Generate a shadow and composite with the original image
  shadow-only  Output only the shadow layer (no original)
  capabilities List supported shadow types and parameters
  selftest     Run internal self-verification
  help         Print this message or the help of the given subcommand(s)
```

### Input and output

Both `--input` and `--output` accept a file path, or `-` to read from stdin / write to stdout.

```bash
# Pipe an image in and get the result back on stdout
cat icon.png | shadow-cli generate --input - --output - --type drop > out.png
```

Supported input formats: **PNG, JPEG, WebP, BMP, GIF, TIFF**.
Supported output formats: **PNG, JPEG, WebP, BMP, GIF, TIFF** (select with `--format`).

> **Note** — JPEG has no alpha channel. Transparent areas are composited onto white when
> encoding to JPEG.

### Options

| Option | Type | Default | Applies to |
|--------|------|---------|------------|
| `--type` | `drop` \| `contact` \| `curved` \| `long` \| `perspective` \| `inner` | `drop` | all |
| `--opacity` | float 0.0–1.0 | `0.5` | all |
| `--offset-x` | int (px) | `5` | drop, inner |
| `--offset-y` | int (px) | `5` | drop, inner |
| `--blur` | float (σ px) | `10` | drop, contact, curved, inner, perspective |
| `--color` | `#RRGGBB` or `#RRGGBBAA` | `#000000` | all |
| `--scale` | float | `1.0` | drop, contact |
| `--angle` | int (deg) | `45` | long |
| `--length` | int (px) or `auto` | `auto` | long |
| `--fade` | `linear` \| `exp` \| `none` | `linear` | long |
| `--edge` | `top` \| `bottom` \| `left` \| `right` | `bottom` | curved |
| `--curve-depth` | float (px) | `20` | curved |
| `--light-x` | float | `-1` | perspective |
| `--light-y` | float | `-1` | perspective |
| `--light-z` | float | `40` | perspective |
| `--canvas-expand` | int (px) | `20` | all |
| `--format` | `png` \| `jpeg` \| `webp` \| `bmp` \| `gif` \| `tiff` | `png` | all |
| `--background` | hex colour or `transparent` | `transparent` | all |
| `--shadow-only` | flag | off | all |

> **Tip** — Negative numeric values need the `=` form: `--light-x=-1`, not `--light-x -1`.

### JSON protocol

Every command prints a single line of JSON on stdout:

```json
{"protocol":1,"ok":true,"output":"icon_shadowed.png","width":296,"height":296}
```

Errors go to stderr as JSON, with a distinct exit code:

| Exit code | Meaning | Error code |
|-----------|---------|------------|
| `0` | Success | — |
| `2` | Invalid arguments | `E_ARGS` |
| `3` | I/O failure (missing file, permissions) | `E_IO` |
| `1` | Runtime failure (decode, encode, processing) | `E_RUNTIME` |

```json
{"protocol":1,"error":{"code":"E_ARGS","message":"invalid format: bmp (expected png/jpeg/webp/bmp/gif/tiff)"}}
```

## Algorithm notes

Each shadow type is a distinct pipeline over the alpha-derived silhouette:

- **Drop** — silhouette → colour flood at target opacity → translate by (x, y) → Gaussian blur →
  composite beneath the original.
- **Contact** — silhouette → dilate slightly to widen the base → tight blur → composite beneath.
- **Curved** — the silhouette's bounding edge becomes a quadratic Bézier; the region between the
  curve and the edge is filled with a gradient that fades away from the object.
- **Long** — boundary pixels are traced along a ray at the given angle; each ray is filled with a
  gradient from full opacity at the edge to zero at its terminus.
- **Perspective** — the silhouette is projected onto a ground plane using a pinhole camera model
  with a virtual light at (light-x, light-y, light-z); the projected region is blurred.
- **Inner** — the silhouette is offset, blurred, and subtracted from itself, leaving a gradient that
  is strongest at the edge and fades to nothing toward the centre; clipped to the shape interior.

The parameter model deliberately mirrors the semantics of the SVG Filter Effects Module
(`feDropShadow`, `feOffset`, `feGaussianBlur`, `feFlood`), so the concepts transfer — but the
implementation is purely raster.

## Development

```bash
# Unit tests
cd cli && cargo test

# Full local acceptance gate (unit tests, contract tests, selftest, component structure, resources)
python3 scripts/accept_local.py

# CLI contract tests only
python3 tests/test_cli.py

# Component structure + host contract
python3 scripts/test_4d.py
```

### Project layout

```
shadow/
├── cli/                    # Rust CLI source
│   └── src/
│       ├── main.rs         # Argument parsing and command dispatch
│       ├── protocol.rs     # JSON protocol v1
│       ├── image_io.rs     # Image decoding and encoding
│       ├── alpha.rs        # Alpha channel operations (masks)
│       ├── blur.rs         # Gaussian blur
│       ├── composite.rs    # Canvas expansion and layer compositing
│       └── shadow/         # One module per shadow type
├── component/shadow/       # 4D component wrapper
├── tests/                  # Contract tests and fixtures
├── scripts/                # Build, package, and acceptance scripts
└── docs/images/            # README artwork
```

## License

MIT — see [LICENSE](LICENSE).

Third-party Rust crates retain their own licenses (MIT, MIT/Apache-2.0); notices are collected in
`component/shadow/Resources/licenses/`.
