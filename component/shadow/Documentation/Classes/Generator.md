# Generator

`cs.Shadow.Generator.new(target : Text)` creates the image shadow feature,
backed by the bundled `shadow-cli` executable (protocol version 1). The
namespace is configured independently of the repository/component name; within
the component the class is `cs.Generator`.

`target` may be omitted on macOS (universal). On Windows, explicitly pass
`"Windows-x64"`. `"macOS-universal"` is also accepted on macOS. Other target
values produce `unsupported_architecture`; no processor-name heuristic is used.

| Method | Result |
| --- | --- |
| `generate(input; output; options) : Object` | Shadow composited with the original image, written to `output` |
| `shadowOnly(input; output; options) : Object` | Shadow layer only, written to `output` |
| `generatePicture(input; options) : Object` | `value.picture` is a `4D.Picture` of the composited result |
| `shadowOnlyPicture(input; options) : Object` | `value.picture` is a `4D.Picture` of the shadow layer only |
| `version() : Object` | `value` is the `{protocol, version}` envelope |
| `capabilities() : Object` | `value` is the `{protocol, capabilities}` envelope |

`input` accepts a `4D.File`, a Text platform path, a `4D.Picture` or a `Blob`.
Pictures are encoded to a temporary PNG and blobs are written to a temporary
file before the CLI runs; both are deleted afterwards. `Blob` input is expected
to already contain a supported image format (PNG, JPEG, WebP, BMP, GIF, TIFF) —
the CLI detects the format from the bytes, not the file extension.
`output` accepts a `4D.File` or a Text platform path.

`generatePicture`/`shadowOnlyPicture` stage both input and output as temporary
PNG files inside the call and always delete them, so picture mode never leaves
files behind. `--format png` is forced for picture output to preserve the alpha
channel; an explicit `format` option is overridden in picture mode.

## Options

All optional; omitted keys keep the CLI defaults. Unknown keys fail with
`invalid_argument` before any process is launched.

| Option | Type | Default | Applies to |
|--------|------|---------|------------|
| `type` | Text | `"drop"` | all — `drop`, `contact`, `curved`, `long`, `perspective`, `inner` |
| `opacity` | Number | `0.5` | all (0.0–1.0) |
| `offset-x` | Number | `5` | drop, inner |
| `offset-y` | Number | `5` | drop, inner |
| `blur` | Number | `10` | drop, contact, curved, inner, perspective |
| `color` | Text | `"#000000"` | all — `#RRGGBB` or `#RRGGBBAA` |
| `scale` | Number | `1.0` | drop, contact |
| `angle` | Number | `45` | long (degrees) |
| `length` | Text/Number | `"auto"` | long — pixels or `"auto"` |
| `fade` | Text | `"linear"` | long — `linear`, `exp`, `none` |
| `edge` | Text | `"bottom"` | curved — `top`, `bottom`, `left`, `right` |
| `curve-depth` | Number | `20` | curved |
| `light-x` | Number | `-1` | perspective |
| `light-y` | Number | `-1` | perspective |
| `light-z` | Number | `40` | perspective |
| `canvas-expand` | Number | `20` | all (pixels of padding) |
| `format` | Text | `"png"` | file mode — `png`, `jpeg`, `webp`, `bmp`, `gif`, `tiff` |
| `background` | Text | `"transparent"` | all — hex colour or `"transparent"` |

Numeric options accept a Number or a decimal Text. `Null` option values are
treated as unset. Enum and range validation is performed by the CLI itself and
reported as `E_ARGS`; the component only rejects unknown keys, wrong value
types and embedded NUL characters.

## Result and error shape

All methods are synchronous, close stdin and enforce the 30-second process
timeout. Success is `{ok:true, stdout:Text, stderr:Text, exitCode:0, value}`.
For `generate`/`shadowOnly`, `value` is the CLI response object
`{protocol:1, ok:true, output, width, height}`. For the picture methods,
`value` is `{picture:4D.Picture, width, height, format:"png"}`. For `version`
and `capabilities`, `value` is the decoded JSON envelope.

Failures have `ok:false` and `error:{code,message}`. Nonzero CLI exits are
decoded from the stderr JSON envelope, so `error.code` is the CLI's own
`E_ARGS` (exit 2), `E_IO` (exit 3) or `E_RUNTIME` (exit 1). Non-envelope
launch/process failures keep `missing_executable`, `unsupported_platform`,
`unsupported_architecture`, `launch_failed`, `process_error`,
`process_terminated`, `cli_error` or `invalid_protocol`. Argument problems
rejected before launch use `invalid_argument`.

Unicode, spaces, quotes, backslashes, newlines and shell metacharacters in
paths are literal data, never shell instructions.

## Examples

```4d
var $tool : cs.Shadow.Generator
var $target : Text
$target:="macOS-universal"
If (Is Windows)
  $target:="Windows-x64"
End if
$tool:=cs.Shadow.Generator.new($target)

// File in, file out — drop shadow
var $result : Object
$result:=$tool.generate( \
  Folder(fk resources folder).file("icon.png"); \
  Folder(fk temporary folder).file("icon_shadowed.png"); \
  New object("type"; "drop"; "blur"; 12; "opacity"; 0.4; "offset-x"; 8; "offset-y"; 8))
If ($result.ok)
  // $result.value.width / .height describe the output image
Else
  ALERT($result.error.code+": "+$result.error.message)
End if
```

```4d
// Picture in, picture out — no files to manage
var $result : Object
$result:=$tool.generatePicture($myPicture; New object("type"; "inner"; "blur"; 10; "opacity"; 0.6))
If ($result.ok)
  // $result.value.picture is a 4D.Picture ready to display or store
End if
```

```4d
// Shadow layer only, as a picture
$result:=$tool.shadowOnlyPicture($myPicture; New object("type"; "long"; "angle"; 45; "fade"; "exp"))
```

```4d
// Blob input (file output)
var $blob : Blob
$blob:=File("/DATA/photo.jpg"; fk platform path).getContent()
$result:=$tool.generate($blob; Folder(fk temporary folder).file("photo_shadow.png"); New object("type"; "contact"))
```

```4d
// Introspection
$result:=$tool.version()       // value.version e.g. "21.0.2"
$result:=$tool.capabilities()  // value.capabilities.types: drop, contact, curved, long, perspective, inner
```
