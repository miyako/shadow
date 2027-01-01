# AGENTS.md — Shadow CLI Project Playbook

> **For**: AI agents working on the `miyako/shadow` repository
> **Paradigm**: THINK/ASK → RUN → Verify → Accept

---

## 1. Project Identity

| Field | Value |
|-------|-------|
| Repository | `miyako/shadow` |
| Namespace | `Shadow` |
| CLI binary | `shadow-cli` |
| Language | Rust 1.99+ |
| License | MIT |
| Protocol version | 1 |

## 2. Architecture

- **CLI** (`cli/`): Rust binary that generates shadow images. JSON protocol on stdout, errors on stderr.
- **Component** (`component/shadow/`): source 4D component wrapping the CLI via `SystemWorker`; release archives place it under `shadow.4dbase/Contents/`.
- **Tests** (`tests/`): CLI contract vectors, visual fixtures, 4D host smoke tests.

## 3. CLI Protocol

- One JSON line, LF-terminated on stdout for protocol responses.
- Image data: never in JSON — file paths or raw binary via stdin/stdout.
- Exit codes: 0=success, 1=runtime, 2=args, 3=I/O.

## 4. Shadow Types

| Type | Key Parameters |
|------|---------------|
| `drop` | offset-x, offset-y, blur, color, opacity, scale |
| `contact` | blur, scale, color, opacity |
| `curved` | edge, curve-depth, blur, color, opacity |
| `long` | angle, length, fade, color, opacity |
| `perspective` | light-x, light-y, light-z, blur, color, opacity |
| `inner` | offset-x, offset-y, blur, color, opacity |

## 5. Build Commands

```bash
# Build CLI
cd cli && cargo build --release

# Run tests
cd cli && cargo test

# Run selftest
cli/target/debug/shadow-cli selftest

# Generate a shadow
shadow-cli generate --input image.png --output out.png --type drop
```

## 6. 4D Component Rules

- Use `cs.Generator` internally, `cs.Shadow.Generator` for host.
- Validate all options before processing.
- Reject embedded NUL in arguments.
- Never use `cmd /c`, `bash -c`, or unquoted paths.
- `dataType:"text"`, `encoding:"UTF-8"`, `hideWindow:true`, `timeout:30`.
- Close stdin with `.closeInput()` before `.wait()`.

## 7. Development Rules

- All output must be deterministic for the same input + params.
- Never panic on user input — return structured errors.
- Every public function must have a unit test.
- Respect the `cli-contract.json` vectors — they are the source of truth.
- Build all targets from the same commit/SHA.
- `assets/logo.png` is the only icon source and must be a non-interlaced 512x512 8-bit RGBA PNG; the Icons workflow derives `assets/logo.svg` and `component/shadow/Resources/logo.*`, and CI runs `scripts/generate_icons.py --check`. To make it from full-size artwork, run `python3 scripts/generate_icons.py --from-source` (scales `assets/logo-source.png`, or a given image, with Pillow).
- Local acceptance is always `result:partial, release_ready:false`.

## 8. File Layout

```
shadow/
├── cli/              ← Rust CLI source
├── component/shadow/ ← 4D component
├── scripts/          ← Build/test scripts
├── tests/            ← Test vectors + fixtures
├── AGENTS.md         ← This file
├── PROJECT_CHARTER.md
├── template.json
├── package.json
├── Info.plist          ← authoritative component version (21.0.0)
└── workflow-contract.json
```

## 9. Release layout and single-dispatch contract

The repository-level migration explicitly overrides the old separate-bump
requirement. `Info.plist` at the repository root is the authoritative component
version (initially `21.0.0`); `template.json`, `package.json`, Cargo metadata,
CLI/host contracts, and class documentation are synchronized with it by
`scripts/bump_version.py`.

**Build & Release** is the only version/release entry point. Its `mode` input
accepts `patch`, `minor`, or `major` (default `patch`). One prepared commit is
pushed to `main` before the existing native, signing, packaging, and verification
jobs run; the release tag is created only after those gates pass and points to
that prepared commit. Do not restore a separate bump dispatch or add tag,
prerelease, dry-run, candidate, or publish inputs.

Release ZIPs use `shadow.4dbase/Contents/` with explicit directory records,
`Contents/Info.plist`, and resources/libraries below `Contents/`. Source files
remain under `component/shadow/`; do not move or rewrite the historical tags or
releases.
