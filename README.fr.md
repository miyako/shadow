# shadow

**Générez des effets d'ombre pour vos images** — une CLI Rust rapide et autonome, également
packagée en composant 4D.

[English](README.md) · [日本語](README.ja.md) · [Français](README.fr.md)

---

![Ombre portée](docs/images/drop.png)

## Ce que ça fait

`shadow-cli` prend une image avec canal alpha et produit une ombre derrière elle — ce genre
d'indice de profondeur que l'on voit sous les boutons, les cartes, les icônes et les panneaux
flottants.

Six styles d'ombre sont disponibles :

| Type | Description |
|------|-------------|
| `drop` | L'ombre d'élévation classique — décalée, floutée, composée sous l'objet |
| `contact` | Ombre au sol serrée, pour un objet posé sur une surface |
| `curved` | Objet qui se soulève ou se décolle d'une surface le long d'un bord |
| `long` | Ombre directionnelle dramatique projetée à angle fixe |
| `perspective` | Ombre projetée sur un plan de sol depuis une source lumineuse virtuelle |
| `inner` | Ombre interne — assombrit le bord intérieur de la forme |

Les six reposent sur une fondation commune : extraire le canal alpha de l'image pour obtenir une
silhouette, puis la transformer, la flouter et la colorer.

## Exemples

### Ombre portée

Une ombre douce décalée vers le bas à droite, comme si la lumière venait du coin supérieur gauche.

```bash
shadow-cli generate --input icon.png --output icon_shadowed.png \
  --type drop --blur 12 --opacity 0.4 --offset-x 8 --offset-y 8
```

![Ombre portée](docs/images/drop.png)

### Ombre de contact

Une ombre serrée qui épouse la base de l'objet — utile pour poser une interface au sol.

```bash
shadow-cli generate --input icon.png --output contact.png \
  --type contact --blur 6 --opacity 0.5
```

![Ombre de contact](docs/images/contact.png)

### Ombre incurvée

L'objet semble se soulever du sol, l'ombre s'arrondissant sous lui.

```bash
shadow-cli generate --input icon.png --output curved.png \
  --type curved --edge bottom --curve-depth 25 --blur 4 --opacity 0.4
```

![Ombre incurvée](docs/images/curved.png)

### Ombre longue

Une ombre allongée balayant le canevas à 45°.

```bash
shadow-cli generate --input icon.png --output long.png \
  --type long --angle 45 --fade linear --opacity 0.3
```

![Ombre longue](docs/images/long.png)

### Ombre en perspective

Une ombre projetée au sol, étirée à l'opposé d'une source lumineuse virtuelle.

```bash
shadow-cli generate --input icon.png --output perspective.png \
  --type perspective --light-x=-1 --light-y=-1 --light-z=30 --blur 6 --opacity 0.4
```

![Ombre en perspective](docs/images/perspective.png)

### Ombre interne

Une ombre interne qui assombrit l'intérieur du bord de la forme — l'effet « bouton enfoncé ».

```bash
shadow-cli generate --input icon.png --output inner.png \
  --type inner --blur 10 --opacity 0.6 --offset-x 4 --offset-y 4
```

![Ombre interne](docs/images/inner.png)

## Installation

### Télécharger une release

Récupérez l'archive correspondant à votre plateforme depuis
[GitHub Releases](https://github.com/miyako/shadow/releases) :

| Plateforme | Archive |
|------------|---------|
| macOS (Apple Silicon + Intel) | `shadow-cli-macos-universal.zip` |
| Windows x64 | `shadow-cli-windows-x64.zip` |

Les binaires macOS sont signés avec un Developer ID et notariés par Apple : Gatekeeper ne
vous affichera aucun avertissement.

```bash
unzip shadow-cli-macos-universal.zip
chmod +x shadow-cli
sudo mv shadow-cli /usr/local/bin/
```

### Compiler depuis les sources

Rust 1.99 ou plus récent est requis.

```bash
git clone https://github.com/miyako/shadow.git
cd shadow/cli
cargo build --release
# binaire : cli/target/release/shadow-cli
```

### Utiliser comme composant 4D

`component/shadow/` est un véritable composant 4D qui encapsule `shadow-cli` :
l'hôte appelle `cs.Shadow.Generator` et le composant lance l'exécutable
fourni comme processus séparé via `4D.SystemWorker`. Installez-le via le
gestionnaire de dépendances 4D ou en copiant le composant dans le dossier
`Components/` de l'hôte ; la CLI est livrée dans le composant sous
`shadow.4dbase/Contents/Resources/bin/`.

Le code hôte utilise l'espace de noms `Shadow` ; le code interne du composant
utilise `cs.Generator`. La classe publique est **`Generator`** avec six
méthodes : `generate`, `shadowOnly`, `generatePicture`, `shadowOnlyPicture`,
`version` et `capabilities`. Référence complète de l'API :
[Documentation/Classes/Generator.md](component/shadow/Documentation/Classes/Generator.md)
(helpers : [_CLI](component/shadow/Documentation/Classes/_CLI.md),
[_Process](component/shadow/Documentation/Classes/_Process.md)).

```4d
var $tool : cs.Shadow.Generator
var $target : Text
var $result : Object
$target:="macOS-universal"
If (Is Windows)
  $target:="Windows-x64"
End if
$tool:=cs.Shadow.Generator.new($target)

// Fichier en entrée, fichier en sortie — ombre portée douce
$result:=$tool.generate( \
  Folder(fk resources folder).file("icon.png"); \
  Folder(fk temporary folder).file("icon_shadowed.png"); \
  New object("type"; "drop"; "blur"; 12; "opacity"; 0.4; "offset-x"; 8; "offset-y"; 8))
If ($result.ok)
  ALERT("Shadow written: "+String($result.value.width)+"x"+String($result.value.height))
Else
  ALERT($result.error.code+": "+$result.error.message)
End if

// Image en entrée, image en sortie — aucun fichier à gérer
$result:=$tool.generatePicture($myPicture; New object("type"; "inner"; "blur"; 10))
If ($result.ok)
  // $result.value.picture est un 4D.Picture affichable
End if
```

Les entrées acceptent `4D.File`, un chemin Text, `4D.Picture` ou `Blob` ; les
sorties acceptent `4D.File` ou un chemin Text. Les méthodes image utilisent des
fichiers PNG temporaires en interne et les suppriment toujours. Les appels sont
synchrones avec un délai de 30 secondes. Le succès renvoie
`{ok:true, value:{...}}` ; les échecs renvoient `{ok:false, error:{code,message}}`
où `code` est le `E_ARGS`, `E_IO` ou `E_RUNTIME` de la CLI, ou un code du
composant tel que `invalid_argument`, `missing_executable` ou
`invalid_protocol`.

## Utilisation

```
shadow-cli <COMMAND>

Commands:
  generate     Generate a shadow and composite with the original image
  shadow-only  Output only the shadow layer (no original)
  capabilities List supported shadow types and parameters
  selftest     Run internal self-verification
  help         Print this message or the help of the given subcommand(s)
```

### Entrées et sorties

`--input` et `--output` acceptent tous deux un chemin de fichier, ou `-` pour lire sur stdin /
écrire sur stdout.

```bash
# piping d'une image en entrée, résultat sur stdout
cat icon.png | shadow-cli generate --input - --output - --type drop > out.png
```

Formats d'entrée pris en charge : **PNG, JPEG, WebP, BMP, GIF, TIFF**.
Formats de sortie pris en charge : **PNG, JPEG, WebP, BMP, GIF, TIFF** (sélectionnés via `--format`).

> **Remarque** — JPEG ne gère pas le canal alpha. Lors de l'encodage en JPEG, les zones
> transparentes sont composées sur du blanc.

### Options

| Option | Type | Défaut | S'applique à |
|--------|------|--------|--------------|
| `--type` | `drop` \| `contact` \| `curved` \| `long` \| `perspective` \| `inner` | `drop` | tous |
| `--opacity` | float 0.0–1.0 | `0.5` | tous |
| `--offset-x` | int (px) | `5` | drop, inner |
| `--offset-y` | int (px) | `5` | drop, inner |
| `--blur` | float (σ px) | `10` | drop, contact, curved, inner, perspective |
| `--color` | `#RRGGBB` ou `#RRGGBBAA` | `#000000` | tous |
| `--scale` | float | `1.0` | drop, contact |
| `--angle` | int (degrés) | `45` | long |
| `--length` | int (px) ou `auto` | `auto` | long |
| `--fade` | `linear` \| `exp` \| `none` | `linear` | long |
| `--edge` | `top` \| `bottom` \| `left` \| `right` | `bottom` | curved |
| `--curve-depth` | float (px) | `20` | curved |
| `--light-x` | float | `-1` | perspective |
| `--light-y` | float | `-1` | perspective |
| `--light-z` | float | `40` | perspective |
| `--canvas-expand` | int (px) | `20` | tous |
| `--format` | `png` \| `jpeg` \| `webp` \| `bmp` \| `gif` \| `tiff` | `png` | tous |
| `--background` | couleur hexadécimale ou `transparent` | `transparent` | tous |
| `--shadow-only` | option | désactivée | tous |

> **Astuce** — Les valeurs numériques négatives nécessitent la forme `=` : `--light-x=-1`, et non
> `--light-x -1`.

### Protocole JSON

Chaque commande affiche une seule ligne de JSON sur stdout :

```json
{"protocol":1,"ok":true,"output":"icon_shadowed.png","width":296,"height":296}
```

Les erreurs sont écrites sur stderr au format JSON, avec un code de sortie distinct :

| Code de sortie | Signification | Code d'erreur |
|----------------|---------------|---------------|
| `0` | Succès | — |
| `2` | Arguments invalides | `E_ARGS` |
| `3` | Erreur d'E/S (fichier absent, permissions) | `E_IO` |
| `1` | Erreur d'exécution (décodage, encodage, traitement) | `E_RUNTIME` |

```json
{"protocol":1,"error":{"code":"E_ARGS","message":"invalid format: bmp (expected png/jpeg/webp/bmp/gif/tiff)"}}
```

## Notes sur les algorithmes

Chaque type d'ombre correspond à un pipeline distinct appliqué à la silhouette dérivée du canal
alpha :

- **Drop** — silhouette → remplissage de couleur à l'opacité voulue → translation (x, y) → flou
  gaussien → composition sous l'original.
- **Contact** — silhouette → légère dilatation pour élargir la base → flou serré → composition
  dessous.
- **Curved** — le bord englobant de la silhouette devient une Bézier quadratique ; la zone entre
  la courbe et le bord est remplie d'un dégradé qui s'estompe en s'éloignant de l'objet.
- **Long** — les pixels de contour sont tracés le long d'un rayon à l'angle donné ; chaque rayon est
  rempli d'un dégradé allant de l'opacité maximale au bord jusqu'à zéro à son extrémité.
- **Perspective** — la silhouette est projetée sur un plan de sol via un modèle de caméra sténopé
  avec une source virtuelle en (light-x, light-y, light-z) ; la zone projetée est floutée.
- **Inner** — la silhouette est décalée, floutée, puis soustraite d'elle-même, ce qui laisse un
  dégradé maximal au bord et nul vers le centre ; le résultat est découpé sur l'intérieur de la
  forme.

Le modèle de paramètres reprend volontairement la sémantique du SVG Filter Effects Module
(`feDropShadow`, `feOffset`, `feGaussianBlur`, `feFlood`) pour que les notions se transposent —
mais l'implémentation est purement matricielle.

## Développement

```bash
# tests unitaires
cd cli && cargo test

# recette locale complète (tests unitaires, tests de contrat, selftest, structure du composant, ressources)
python3 scripts/accept_local.py

# tests de contrat CLI uniquement
python3 tests/test_cli.py

# structure du composant + contrat hôte
python3 scripts/test_4d.py
```

### Organisation du projet

```
shadow/
├── cli/                    # code source de la CLI Rust
│   └── src/
│       ├── main.rs         # analyse des arguments et dispatch des commandes
│       ├── protocol.rs     # protocole JSON v1
│       ├── image_io.rs     # décodage et encodage des images
│       ├── alpha.rs        # opérations sur le canal alpha (masques)
│       ├── blur.rs         # flou gaussien
│       ├── composite.rs    # extension du canevas et composition des calques
│       └── shadow/         # un module par type d'ombre
├── component/shadow/       # encapsulation en composant 4D
├── tests/                  # tests de contrat et fixtures
├── scripts/                # scripts de build, packaging et recette
└── docs/images/            # illustrations du README
```

## Licence

MIT — voir [LICENSE](LICENSE).

Les crates Rust tiers conservent leurs propres licences (MIT, MIT/Apache-2.0) ; les notices sont
regroupées dans `component/shadow/Resources/licenses/`.

---

<div align="center">

**shadow** — génération d'ombres d'images en Rust

</div>
