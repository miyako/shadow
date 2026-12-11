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

### Windows signing pilot (maintainers)

**Central-service preparation (not wired):** the existing Build & Release
`build-windows` job exposes `unsigned-artifact-id` (the numeric same-run artifact
ID returned by pinned upload-artifact v4) and `unsigned-archive-sha256` (the
SHA-256 of `shadow-cli-windows-x64.zip`, not GitHub's outer artifact digest).
The archive layout and release consumers are unchanged. No central caller is
configured yet: the reviewed reusable-workflow commit SHA and final input/output
contract must arrive before adding the call or consuming signed output/evidence.
Do not dispatch Build & Release for preparation; it still publishes releases.

**Paused prototype:** do not enable or dispatch this direct-login pilot. Integration
must wait for the central reusable signing workflow contract. The setup below is
preserved for review, not authorization to provision or activate it.

`.github/workflows/sign-windows-pilot.yml` is a manual, **nonpublishing** pilot,
not part of Build & Release. It does not rebuild, change releases, replace assets,
or repackage the 4D component. Windows release builds remain unchanged and unsigned.
Prepared workflow code is not evidence that an executable has been signed.

The pilot signs a copy of the exact Windows executable from successful
[build run 48463249360](https://github.com/miyako/shadow/actions/runs/48463249360):
commit `9ca46c3f90b2fc4a4db82a49984cfd26b29a5086`, artifact ID `16361673194`.
The workflow pins the artifact's digest, inner ZIP checksum and unsigned EXE
checksum; it fails if the artifact expires or any identity/byte check fails.
Do not substitute a mutable release download or rebuild that old commit. A future
input requires a newly reviewed successful build and updated provenance pins.

Before enabling or dispatching, an authorized administrator must:

1. Create a **separate** Entra application and service principal for this pilot.
   Do not reuse or alter Docling's principal, federation or role assignments.
   Grant only **Artifact Signing Certificate Profile Signer** on the existing
   `fourD-japan/fourD-public` certificate profile, not the subscription or account.
   The exact scope is
   `/subscriptions/<subscription-id>/resourceGroups/<resource-group>/providers/Microsoft.CodeSigning/codeSigningAccounts/fourD-japan/certificateProfiles/fourD-public`.
   Application provisioning/federation requires an authorized app owner or Entra
   application administrator; granting the role requires an administrator with
   `Microsoft.Authorization/roleAssignments/write` at that scope.
2. Add one exact federated credential to the new application, with issuer
   `https://token.actions.githubusercontent.com`, audience
   `api://AzureADTokenExchange`, and subject
   `repo:miyako@1725068/shadow@1463546635:ref:refs/heads/main`.
   GitHub's read-only OIDC configuration API confirms this repository uses immutable
   subjects; the older `repo:miyako/shadow:ref:refs/heads/main` form will not match.
   Do not change the repository's subject template, use wildcards, or add owner-wide trust.
3. Review and protect `main` and its workflow changes before enabling this
   credential. **This subject authorizes all OIDC-enabled workflows on this exact
   repository's main branch, not just this workflow file.** The dispatch guard is
   an additional check, not an Azure workflow-path restriction. Branch protection
   was not enabled when this pilot was prepared. If that trust boundary is not
   acceptable, leave the pilot disabled until the central reusable service can
   enforce a reviewed workflow identity; do not broaden federation.
4. Configure these repository **Actions variables**, not credential secrets:

   | Variable | Value |
   |----------|-------|
   | `SHADOW_SIGNING_PILOT_TENANT_ID` | Azure tenant/directory UUID |
   | `SHADOW_SIGNING_PILOT_CLIENT_ID` | New pilot application's client UUID |
   | `SHADOW_SIGNING_PILOT_SUBSCRIPTION_ID` | Subscription UUID containing the profile |
   | `SHADOW_SIGNING_PILOT_EXPECTED_SUBJECT` | Exact certificate Subject DN from the approved publisher/profile |
   | `SHADOW_SIGNING_PILOT_ENABLED` | `true`, only after the preceding review and setup |

5. After reviewing and landing this workflow, manually dispatch **Windows signing
   pilot (no release)** on `main` only. Its exact workflow identity is
   `miyako/shadow/.github/workflows/sign-windows-pilot.yml@refs/heads/main`;
   no environment is used, so its subject retains the main-branch context.

Signing uses Japan East (`https://jpe.codesigning.azure.net/`), SHA-256 and an
RFC 3161 timestamp. Only the staged `shadow-cli.exe` is passed to the pinned
Microsoft action; no source checkout, build, executable invocation or credential
secret is needed. The job has read-only repository/artifact access plus OIDC.
It requires Windows Authenticode `Valid`, the exact approved Subject, a timestamp
certificate and successful `signtool verify /pa /all /v /tw` before uploading.

A successful run produces a **new seven-day Actions artifact** named
`shadow-cli-windows-x64-signed-pilot-<run-id>-<attempt>` containing a ZIP with
the signed EXE, its new SHA-256, `provenance.json` linking the unsigned and signed
bytes and both workflow/source commits, and `verification.txt`. Only that verified
output demonstrates a real signed pilot. It is not a release or a signed component.
Disable the pilot variable and remove its dedicated federation/role assignment
after the pilot or when migrating to the central service; do not modify Docling.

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
