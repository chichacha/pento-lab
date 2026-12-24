# Pento Lab

**Five squares. Endless possibilities.**

A playful exploration of pentominoes through interactive 3D characters, puzzle visualizations, and creative illustration tools.

A pentomino is a shape made from exactly five edge-connected squares. There are twelve distinct free pentominoes, conventionally named F, I, L, N, P, T, U, V, W, X, Y and Z. Together they occupy 60 squares. Pento Lab gives each of these shapes a personality and invites you to explore what happens when they come together.

[Enter Pento Lab](index.html) · English / 日本語

## Explore and create

| Experience | Description |
| --- | --- |
| [Meet the twelve](models.html) | Meet the original 3D characters, read their stories, select a friend from the interactive board and orbit around the sculpture. |
| [Solution gallery](puzzle.html) | Explore 2,339 arrangements of the twelve pieces on a 6 × 10 board. Browse, shuffle or autoplay the layouts and switch between front and angled views. |
| [PentoFigure — 2D](gomasu_utility_2d.html) | Compose illustrations on a configurable grid. Rotate, flip, duplicate and arrange pieces; experiment with gravity, colour palettes and presentation settings. |
| [PentoStack — 3D](gomasu_utility_3d.html) | Create spatial compositions by turning, tipping, rolling and stacking pieces. Orbit, zoom and capture the sculpture from different viewpoints. |

Both creative tools include illustrated instructions and keyboard shortcuts. **Save image** downloads one PNG without changing the filename. **Save step** downloads one PNG and advances the filename (for example, `fig_001.png`, `fig_002.png`, `fig_003.png`) — useful for illustrated instructions. When the sequence is finished, give your composition a name and choose **Save project** to download the editable JSON once. Use **Open project** to reopen it. Your latest composition stays in your browser; export JSON to share it or save a lasting copy.

The board in PentoFigure and floor in PentoStack remain visible in **Edit** mode. **Board in artwork** (2D) or **Floor in artwork** (3D) immediately switches to **Artwork preview**, which uses the PNG export framing and style. Return to Edit to place pieces. **Reset style** restores the original look and export settings without clearing the layout or animation frames (and resets the camera in PentoStack). PentoFigure records the board preference with each animation frame.

Use **Select folder** in either studio to save PNG, JSON and (in PentoFigure) GIF files together. **Open project** starts in that folder on supported browsers. Existing files require confirmation before replacement. Folder access is kept for the current tab only; **Use downloads** switches back to normal browser downloads. On browsers that do not support directory access, the normal download and JSON file picker workflow remains available.

### Animation in PentoFigure (2D)

- **Save step** also records an editable animation frame, including piece placement and presentation settings. Start with an empty board if you want the animation to begin there.
- Open **Preview & GIF** to play and scrub the timeline, delete individual frames or clear all frames without changing your illustration, set the frame interval, final pause, looping and export resolution (480 / 720 / 1080 px long edge), then export an animated GIF.
- **Save project** includes the current layout, recorded frames and GIF settings. Existing projects without an animation timeline still open. Each timeline can contain up to 120 frames; only compact editable snapshots are stored, not embedded PNGs.
- GIF export uses a fixed view encompassing every recorded board and piece position, with the editor's current image aspect ratio. Transparent backgrounds are rendered as white in GIFs; regular PNG transparency is unchanged.
- GIF encoding runs in the browser using [gifenc](https://github.com/mattdesl/gifenc) (MIT, pinned to 1.0.3 via jsDelivr, loaded on export). Nothing is uploaded. PentoStack remains an illustration-only tool.

Japanese is the default language. Choose **EN** in any page header to switch the entire experience to English. The language preference is remembered across pages when local browser storage is available.

## Run locally

No build step, package installation or Quarto project is required. Clone the repository and serve its root:

```sh
git clone https://github.com/chichacha/pento-lab.git
cd pento-lab
python3 -m http.server 8000
```

Open [http://localhost:8000/](http://localhost:8000/) in a modern browser with WebGL support. Opening files directly via `file://` is not supported because the app fetches JSON, GLB files and JavaScript modules.

Three.js is loaded from jsDelivr (pinned to 0.170.0), and Google Fonts provides optional typography. An internet connection is needed for those external resources. The models and puzzle data are served from this repository.

## Publish as a standalone site

The repository root is the site root. For GitHub Pages, select **Settings → Pages**, choose **Deploy from a branch**, then select the desired branch and **/ (root)**. No generated `docs/` directory is needed. All internal links and runtime asset paths are relative, including when the site is hosted under a project URL.

## Repository structure

```text
pento-lab/
├── index.html              # Entry point
├── models.html             # Character gallery
├── models.js
├── puzzle.html             # Solution gallery
├── puzzle.js
├── gomasu_utility_2d.html  # PentoFigure
├── gomasu_utility_3d.html  # PentoStack
├── scene.js                # Shared Three.js scene and asset loading
├── studio-tools.js         # Shared folder destination and artwork preview
├── pento-animation.js      # PentoFigure timeline, framing and GIF encoding
├── i18n.js                 # Bilingual UI, state and translation helpers
├── i18n.css                # Language switch styling
├── studio.css
├── style.css
├── utility.css
└── data/
    ├── characters.json     # Bilingual names and stories, colours, orientations
    └── models/
        ├── F.glb … Z.glb   # Twelve individual character models
        ├── puzzle.glb     # Clickable character board
        ├── kit.glb        # Reusable cubes, faces and letters
        └── solutions.json # 6 × 10 layouts
```

## Data and design

- The original GLB character sculptures, props and materials were exported from Blender.
- The solution viewer uses the actual exported layouts. Animation between layouts is a visual transition, not a solving algorithm.
- Piece identity comes from the pentomino letter in the data rather than the position of an entry in the JSON array.
- The illustration tools automatically load the shared kit and use stand-in pieces if the asset is unavailable. Both support browser downloads, plus writing directly to a user-selected folder on compatible browsers.
- To edit the language copy, see `i18n.js` for static text, `Pento.set` calls for changing UI messages, and `data/characters.json` for the character profiles.

## Origins

Pento Lab grew out of a childhood spent playing with a wooden pentomino puzzle made by my dad. The twelve pieces were familiar fixtures in our home — except when my younger sister hid one. Years later, I gave those familiar shapes names, faces and personalities.

The site is an independent creative companion to my dad's [Pentomino App Series at Shonan M-Lab](https://shonan-mlab.com/info/). His [Pentomino Quest preface](https://shonan-mlab.com/info/preface.html) explores the mathematics and puzzle-making behind the series.

The earlier web experiment lived in the [original project repository](https://github.com/chichacha/psychic-pento-guacamole) under the internal codename Gomasu.

