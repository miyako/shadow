# shadow

**画像にシャドウ効果を与える** — 高速・自己完結型の Rust CLI。4D コンポーネントとしてパッケージングされています。

[English](README.md) · [日本語](README.ja.md) · [Français](README.fr.md)

---

![ドロップシャドウ](docs/images/drop.png)

## 概要

`shadow-cli` はアルファチャネルを持つ画像を受け取り、その背面にシャドウを生成します。
ボタン、カード、アイコン、フローティングパネルなどの下に見える、奥行きを表現する影です。

6 種類のシャドウスタイルが利用できます:

| 種類 | 説明 |
|------|------|
| `drop` | 標準的なelevationシャドウ — オフセット＋ぼかし＋オブジェクトの下に合成 |
| `contact` | 物体が面に接しているような密着した影 |
| `curved` | 一方の辺で曲面から浮かび上がるような影 |
| `long` | 一定角度に長く伸びるドラマチックな影 |
| `perspective` | 仮想光源から地面に投影された影 |
| `inner` | インセットシャドウ — 形状の内側の縁を暗くする |

すべて共通する基盤の上に成り立っています: 画像のアルファチャネルを抽出してシルエットを作り、
transform・ぼかし・着色を適用します。

## 使用例

### ドロップ

左上から照明が当たっているように、右下へオフセットした柔らかい影です。

```bash
shadow-cli generate --input icon.png --output icon_shadowed.png \
  --type drop --blur 12 --opacity 0.4 --offset-x 8 --offset-y 8
```

![ドロップシャドウ](docs/images/drop.png)

### コンタクト

物体の下紧密に寄り添う影。UI 要素を地面に固定する効果に使います。

```bash
shadow-cli generate --input icon.png --output contact.png \
  --type contact --blur 6 --opacity 0.5
```

![コンタクトシャドウ](docs/images/contact.png)

### カーブド

物体が面から浮かび上がるように、その下の影が弧を描いて広がります。

```bash
shadow-cli generate --input icon.png --output curved.png \
  --type curved --edge bottom --curve-depth 25 --blur 4 --opacity 0.4
```

![カーブドシャドウ](docs/images/curved.png)

### ロング

45° の角度でキャンバス全体に伸びる長い影。

```bash
shadow-cli generate --input icon.png --output long.png \
  --type long --angle 45 --fade linear --opacity 0.3
```

![ロングシャドウ](docs/images/long.png)

### eperspective

仮想光源から地面へ投影された、伸びた影。

```bash
shadow-cli generate --input icon.png --output perspective.png \
  --type perspective --light-x=-1 --light-y=-1 --light-z=30 --blur 6 --opacity 0.4
```

![パースペクティブシャドウ](docs/images/perspective.png)

### インナー

形状の内側の縁を暗くする、凹んだボタンのような効果。

```bash
shadow-cli generate --input icon.png --output inner.png \
  --type inner --blur 10 --opacity 0.6 --offset-x 4 --offset-y 4
```

![インナーシャドウ](docs/images/inner.png)

## インストール

### リリースをダウンロード

[GitHub Releases](https://github.com/miyako/shadow/releases) からプラットフォーム-appropriate なアーカイブを取得してください:

| プラットフォーム | アセット |
|------------------|--------|
| macOS (Apple Silicon + Intel) | `shadow-cli-macos-universal.zip` |
| Windows x64 | `shadow-cli-windows-x64.zip` |

macOS のバイナリは Developer ID でコード署名され、Apple の notarization 済みです。
Gatekeeper の警告は表示されません。

```bash
unzip shadow-cli-macos-universal.zip
chmod +x shadow-cli
sudo mv shadow-cli /usr/local/bin/
```

### ソースからビルド

Rust 1.99 以降が必要です。

```bash
git clone https://github.com/miyako/shadow.git
cd shadow/cli
cargo build --release
# バイナリの場所: cli/target/release/shadow-cli
```

### 4D コンポーネントとして使う

`component/shadow/` は `shadow-cli` をラップした実際の 4D コンポーネントです。
ホスト側は `cs.Shadow.Generator` を呼び出し、コンポーネントがバンドルされた
実行ファイルを `4D.SystemWorker` 経由の別プロセスとして起動します。
4D Dependency manager またはホストの `Components/` フォルダへのコピーで
インストールできます。CLI はリリースされたコンポーネントの `shadow.4dbase/Contents/Resources/bin/` に同梱されます。

公開クラスは **`Generator`** で、メソッドは `generate`、`shadowOnly`、
`generatePicture`、`shadowOnlyPicture`、`version`、`capabilities` の 6 つです。
API の詳細は
[Documentation/Classes/Generator.md](component/shadow/Documentation/Classes/Generator.md)
（ヘルパー: [_CLI](component/shadow/Documentation/Classes/_CLI.md)、
[_Process](component/shadow/Documentation/Classes/_Process.md)）を参照してください。

```4d
var $tool : cs.Shadow.Generator
var $target : Text
var $result : Object
$target:="macOS-universal"
If (Is Windows)
  $target:="Windows-x64"
End if
$tool:=cs.Shadow.Generator.new($target)

// ファイル入力・ファイル出力 — ソフトなドロップシャドウ
$result:=$tool.generate( \
  Folder(fk resources folder).file("icon.png"); \
  Folder(fk temporary folder).file("icon_shadowed.png"); \
  New object("type"; "drop"; "blur"; 12; "opacity"; 0.4; "offset-x"; 8; "offset-y"; 8))
If ($result.ok)
  ALERT("Shadow written: "+String($result.value.width)+"x"+String($result.value.height))
Else
  ALERT($result.error.code+": "+$result.error.message)
End if

// ピクチャ入力・ピクチャ出力 — ファイル管理は不要
$result:=$tool.generatePicture($myPicture; New object("type"; "inner"; "blur"; 10))
If ($result.ok)
  // $result.value.picture は表示可能な 4D.Picture
End if
```

入力は `4D.File`、Text パス、`4D.Picture`、`Blob` を受け付け、出力は
`4D.File` または Text パスです。ピクチャ系メソッドは内部で一時 PNG ファイルを
使用し、必ず削除します。呼び出しは同期でタイムアウトは 30 秒です。
成功時は `{ok:true, value:{...}}`、失敗時は `{ok:false, error:{code,message}}`
を返します（`code` は CLI の `E_ARGS`、`E_IO`、`E_RUNTIME`、または
`invalid_argument`、`missing_executable`、`invalid_protocol` など）。

## 使い方

```
shadow-cli <COMMAND>

Commands:
  generate     Generate a shadow and composite with the original image
  shadow-only  Output only the shadow layer (no original)
  capabilities List supported shadow types and parameters
  selftest     Run internal self-verification
  help         Print this message or the help of the given subcommand(s)
```

### 入出力

`--input` と `--output` はどちらもファイルパスを取るか、`-` を指定して stdin / stdout を使えます。

```bash
# 画像をパイプで渡し、結果を stdout から取り出す
cat icon.png | shadow-cli generate --input - --output - --type drop > out.png
```

対応入力形式: **PNG, JPEG, WebP, BMP, GIF, TIFF**
対応出力形式: **PNG, JPEG, WebP, BMP, GIF, TIFF** (`--format` で選択)

> **注意** — JPEG はアルファチャネルを持てません。JPEG にエンコードする際、透明部分は白に合成されます。

### オプション

| オプション | 型 | 既定値 | 適用対象 |
|-----------|-----|-------|---------|
| `--type` | `drop` \| `contact` \| `curved` \| `long` \| `perspective` \| `inner` | `drop` | すべて |
| `--opacity` | float 0.0–1.0 | `0.5` | すべて |
| `--offset-x` | int (px) | `5` | drop, inner |
| `--offset-y` | int (px) | `5` | drop, inner |
| `--blur` | float (σ px) | `10` | drop, contact, curved, inner, perspective |
| `--color` | `#RRGGBB` または `#RRGGBBAA` | `#000000` | すべて |
| `--scale` | float | `1.0` | drop, contact |
| `--angle` | int (度) | `45` | long |
| `--length` | int (px) または `auto` | `auto` | long |
| `--fade` | `linear` \| `exp` \| `none` | `linear` | long |
| `--edge` | `top` \| `bottom` \| `left` \| `right` | `bottom` | curved |
| `--curve-depth` | float (px) | `20` | curved |
| `--light-x` | float | `-1` | perspective |
| `--light-y` | float | `-1` | perspective |
| `--light-z` | float | `40` | perspective |
| `--canvas-expand` | int (px) | `20` | すべて |
| `--format` | `png` \| `jpeg` \| `webp` \| `bmp` \| `gif` \| `tiff` | `png` | すべて |
| `--background` | 16進カラーまたは `transparent` | `transparent` | すべて |
| `--shadow-only` | フラグ | 無効 | すべて |

> **ヒント** — 負の値は `=` 形式が必要です: `--light-x=-1` とし、`--light-x -1` とは書きません。

### JSON プロトコル

すべてのコマンドは stdout に 1 行の JSON を出力します:

```json
{"protocol":1,"ok":true,"output":"icon_shadowed.png","width":296,"height":296}
```

エラーは stderr に JSON で出力され、終了コードで区別できます:

| 終了コード | 意味 | エラーコード |
|-----------|------|------------|
| `0` | 成功 | — |
| `2` | 不正な引数 | `E_ARGS` |
| `3` | I/O エラー (ファイルなし、権限不足) | `E_IO` |
| `1` | 実行時エラー (デコード、エンコード、処理) | `E_RUNTIME` |

```json
{"protocol":1,"error":{"code":"E_ARGS","message":"invalid format: bmp (expected png/jpeg/webp/bmp/gif/tiff)"}}
```

## アルゴリズム解説

各シャドウタイプは、アルファ由来のシルエットに対する固有のパイプラインです:

- **Drop** — シルエット → 指定不透明度で色塗り → (x, y) 平行移動 → ガウシアンぼかし → オリジナルの下に合成。
- **Contact** — シルエット → 少し膨張させて基部を広く → 紧密なぼかし → 下に合成。
- **Curved** — シルエットの境界辺を二次ベジェ曲線とし、曲線と辺の間の領域に、オブジェクトから離れるほど減衰するグラデーションを充填。
- **Long** — 境界ピクセルを指定角度のレイで追跡し、各レイを端点に向けてフル不透明度からゼロへ減衰するグラデーションで充填。
- **Perspective** — 仮想光源 (light-x, light-y, light-z) を用いたピンホールカメラモデルでシルエットを地面に投影し、投影領域をぼかす。
- **Inner** — シルエットをオフセットしてぼかし、自身から減算することで、縁で最も強く中心に向かってゼロになる勾配を得る。形状の内側にクリップ。

パラメータモデルは SVG Filter Effects Module (`feDropShadow`、`feOffset`、`feGaussianBlur`、`feFlood`)
の意味論を意図的に踏襲しています。概念はそのまま移せますが、実装は純粋にラスタです。

## 開発

```bash
# ユニットテスト
cd cli && cargo test

# ローカル受け入れゲート (ユニットテスト、契約テスト、selftest、コンポーネント構造、リソース)
python3 scripts/accept_local.py

# CLI 契約テストのみ
python3 tests/test_cli.py

# コンポーネント構造 + ホスト契約
python3 scripts/test_4d.py
```

### プロジェクト構成

```
shadow/
├── cli/                    # Rust CLI ソース
│   └── src/
│       ├── main.rs         # 引数解析とコマンドディスパッチ
│       ├── protocol.rs     # JSON プロトコル v1
│       ├── image_io.rs     # 画像のデコードとエンコード
│       ├── alpha.rs        # アルファチャネル操作 (マスク)
│       ├── blur.rs         # ガウシアンぼかし
│       ├── composite.rs    # キャンバス拡張とレイヤ合成
│       └── shadow/         # シャドウ種別ごとのモジュール
├── component/shadow/       # 4D コンポーネントラッパー
├── tests/                  # 契約テストとフィクスチャ
├── scripts/                # ビルド・パッケージ・受け入れスクリプト
└── docs/images/            # README 用画像
```

## ライセンス

MIT — [LICENSE](LICENSE) を参照してください。

サードパーティの Rust crate はそれぞれのライセンスを維持しています (MIT, MIT/Apache-2.0)。
通知は `component/shadow/Resources/licenses/` にまとめています。

---

<div align="center">

**shadow** — Rust による画像シャドウ生成

</div>
