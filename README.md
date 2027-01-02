# Pento Lab

**Five squares. Endless possibilities.**

A playful exploration of pentominoes through interactive 3D characters, puzzle visualizations, and creative illustration tools.

A pentomino is a shape made from exactly five edge-connected squares. There are twelve distinct free pentominoes, conventionally named F, I, L, N, P, T, U, V, W, X, Y and Z. Together they occupy 60 squares. Pento Lab gives each of these shapes a personality and invites you to explore what happens when they come together.

[Enter Pento Lab](index.html) · English / 日本語

## Explore and create

| Experience | Description |
| --- | --- |
| [Apps](apps.html) | The four Pentomino Puzzle Series apps, with the right store for each device and the current sale. Apps, links and sale dates come from `/info/apps.json` on the live site; `data/apps.json` adds colours and facts and is the local fallback. |
| [Meet the twelve](models.html) | Meet the original 3D characters, read their stories, select a friend from the interactive board and orbit around the sculpture. |
| [Hint Gallery](puzzle.html) | Watch the complete Pento Town Season 2 film, finish a half-complete 6 × 10 board by dragging, turning and flipping the six loose friends, roll the 3D dice for a different hint, and follow the link to play the Pentomino App Series. |
| [Make it with paper](box.html) | Two kits to print. The pentomino puzzle has twelve pieces, a 6 × 10 board and a starter board. The box kit folds eight friends into boxes without a lid, numbered like a die with one number missing. Colour and colouring-in PDFs for A4 and US Letter, plus an SVG of each page. Opened from the scissors or the glue in the Toolbox. |
| [Pento Toolbox](toolbox.html) | Discover sixteen animated tools in 3D. Play or pause their original Blender animations, orbit and zoom, and see their names in English or easy-to-read Japanese. |
| [Pento Town](town.html) | Watch the twelve animated short stories, all in one film or one by one, then take the opening flight over the island and see it by day, at sunset and at night. |
| [Pento Castles](castles.html) | Special campaign page: guess how many pieces built a clay castle, find the friends from Oz, try twelve castle challenges, then play the puzzle. Linked from the homepage’s Explore section. |
| [Pento Discovery](discovery.html) | Four little secret activities: turn X, fit a square into U, collect routes with W, and discover F’s eight poses. |
| [PentoFigure — 2D](gomasu_utility_2d.html) | Compose illustrations on a configurable grid. Rotate, flip, duplicate and arrange pieces; experiment with colour palettes and presentation settings. |
| [PentoStack — 3D](gomasu_utility_3d.html) | Create spatial compositions by turning, tipping, rolling and stacking pieces. Orbit, zoom and capture the sculpture from different viewpoints with adjustable artwork framing or separate top-down floor plans. |

PentoFigure, PentoStack and my dad's PentoDraw are linked from the strip at the bottom of every page rather than the main menu. The menu and the strip are both lists in `js/menu.js`.

The Toolbox and Discovery are quiet prototypes, not listed on the homepage or in the main navigation. Enter a discovery through the story link on [Uncle Center (X)](models.html#X), [Auntie Hug (U)](models.html#U), [Auntie Step (W)](models.html#W), or [Little Fidget (F)](models.html#F). The other eight profiles have no discovery link yet. Each activity links to its matching Toolbox tools: X has the compass, U the ruler, W the notebook and pencil, and F the protractor. The Toolbox link returns to the discovery that led there.

Pento Town is featured in the homepage’s Explore section and is also accessible via the small “Where do the Pentos live?” sign below the character picker. It is a photography and animation gallery, not a playable town. To add a render, place a web-sized image in `data/town-images/` and add an entry to `data/town.json` with a unique ID, relative image path, width, height and bilingual title, caption and alt text. Use `group: "overview"` for island views in the time-of-day selector, or `group: "landmark"` for the gallery; `timeOfDay` can be `day`, `sunset` or `night`. The images appear in JSON order within each group and can be opened in a larger view. Keep high-resolution masters outside the web repository.

### Maintain Pento Castles

The twelve castles are in `data/castles.json`. To add a film, paste its YouTube link as the castle’s `youtube` value, in quotes. Unlisted videos work; private ones do not. While it is `null` the card says “Film coming soon” and the answer shows a picture of the sorted pieces instead. The pictures are in `data/castle-images/`. The clay colours differ from Pento Lab’s pastels on purpose.

### Maintain the Pento Town stories

- [Story guide](docs/pento-town-stories.md): bilingual episode guide, story summaries, themes and ready-to-use YouTube copy.
- [Story catalogue](data/short-story.json): the editorial source of truth for episode numbers, bilingual titles and descriptions, durations, source filenames and YouTube URLs.
- [Town gallery data](data/town.json): the website's season film, opening film, photographs and episode entries, plus optional curated thumbnails.

To add or revise an episode, update the story guide and story catalogue. Use a clean Shorts URL of the form `https://www.youtube.com/shorts/VIDEO_ID`, or `null` while a video is awaiting upload. Then run `python3 scripts/sync-town-episodes.py` from the repository root. This regenerates only the runtime episode entries, preserving the season film, opening film, photo gallery and existing thumbnails for unchanged videos. Commit both JSON files together with any editorial changes. Update the homepage and town page's episode-count copy if the total changes.

Both creative tools include illustrated instructions and keyboard shortcuts. Each piece-tray tile shows its live usage count (e.g. F × 1): neutral for unused, green for one, and amber for repeats. Counts include pieces in the composition (including an already-placed piece being moved), not a new piece awaiting placement. Multiple copies remain allowed. PentoFigure boards support 1–40 columns and rows; PentoStack floors support 1–16 cells in width and depth, with automatic height up to 200 cells. Enter a **Project name** once, and choose the current **Step** number (starts at 1). The next PNG filename is shown before saving. **Save image** saves the current numbered PNG without changing the step; **Save step** saves the same PNG and advances the number after a successful save. **Save project** uses the unnumbered project name for its editable JSON and remembers the next step. **Open project** restores the name, numbering and layout. The latest composition also stays in browser localStorage; export JSON to keep a lasting copy. The broom icon resets the current studio to its original blank workspace after confirmation. It removes only that studio's stored workspace (not the other studio, exported files or language preference).

The board in PentoFigure and floor in PentoStack remain visible in **Edit** mode. **Board in artwork** (2D) or **Floor in artwork** (3D) immediately switches to **Artwork preview**, which uses the PNG export framing and style. Return to Edit to place pieces. **Reset style** restores the original look and export settings without clearing the layout or recorded step snapshots (and resets the camera in PentoStack). PentoFigure records the board preference with each recorded step.

In PentoStack, **Image framing** controls the PNG independently of the placement floor and editor zoom. **Fit** frames the visible 3D geometry (including the floor only when enabled), avoiding unused board space. Choose another aspect ratio if needed, set the long edge in pixels (256–4096) and margin (0–30%), and check the resulting PNG dimensions in the toolbar. The camera's viewing angle is preserved, and preview uses the same framing as the full-size export. The default is Fit, 2000 px, 6% margin. Framing choices are saved in the project JSON; older projects use these defaults. The sculpture's physical height is derived from its stacked pieces, not a fixed board dimension.

PentoStack offers two **Placement** modes. **Drop from above** follows the falling path down to the first obstruction. **Direct placement** uses a selected column, row and base floor (1F touches the floor), allowing interlocking pieces to fit beside or around other pieces. Click an existing piece to pick it up; its original coordinates are prefilled in Direct placement. A red preview indicates blocked/out-of-bounds cells, and Place piece is enabled only when the final coordinates are valid. Other pieces do not settle when using Direct placement. This is a composition tool: direct placement checks final occupancy, not whether a physical insertion path exists. Arrow keys move the held piece horizontally, Page Up/Page Down change elevation, and Enter places it. The optional **Coordinate guides** label columns C1, C2… and rows R1, R2… on the floor edges and highlight the selected Direct placement coordinates with guide lines. These guides are editor overlays and never appear in the saved artwork or layer sheets. Labels declutter when the view is at a shallow angle; the top view gives the clearest coordinate reference.

Switch to **Layers** for a top-down decomposition of the stack: 1F, 2F, and so on, aligned to the floor's width and depth. Choose all floors as a sheet or an individual floor. For all floors, set Layer columns to Auto or 1–6; Auto with Fit puts up to four floors in one row, while fixed image shapes choose an efficient arrangement. With the floor hidden, all diagrams crop to the same occupied footprint rather than reserving empty board space, preserving alignment even in individual floor exports. The diagrams use the selected colour palette, piece letters and background; the floor checkbox controls empty grid cells. Fit preview shows the entire image, Fit width fills the viewport width for tall sheets, and 100% shows it at the configured PNG resolution. Both detail views are scrollable. Preview zoom never changes the export. Faces are not drawn in these schematic plans. **Save image** and **Save step** export the displayed layer view with the same image shape, long-edge resolution and margin settings. The view itself is read-only, and all geometry remains editable in the original project.

Use **Choose location** in either studio to select a parent folder once. The studio creates (or reuses) the subfolder matching the project name on the first save, unless you selected that exact folder already. For a project named `flower`, the 2D output is:

```text
flower/
  flower_001.png
  flower_002.png
  flower_003.png
  flower.json
```

Existing files require confirmation before replacement. The folder handle lasts for the current tab only; **Use downloads** switches back to normal browser downloads. With no selected location, files still get the same project-based filenames in the browser's usual download location. Web browsers cannot silently create a directory in Downloads without explicit folder access. On browsers without directory access, use the standard download and JSON file picker workflow. Old projects with names such as `fig_007` open as project `fig` at step 7.

### Recorded steps in PentoFigure (2D)

- **Save step** also stores an editable snapshot (piece placement and presentation) in the project JSON, in addition to saving a numbered PNG.
- **Save project** retains the current layout, next step number and up to 120 recorded snapshots. Existing projects with or without an animation timeline still open. Previously saved animation settings are retained for compatibility.
- **Clear recorded steps** is available when a project contains snapshots. It requires confirmation and does not change the layout, step number or existing PNG files.
- Animation playback and GIF export are intentionally not part of the illustration workspace for now. A future standalone animation studio can use the saved project snapshots; the reusable timeline, framing and GIF encoding module remains in the repository.

On a first visit, the site follows the browser's language: Japanese for Japanese browsers, and English otherwise. Use the language switch in any page header to change the entire experience. The language preference is remembered across pages when local browser storage is available.

## Run locally

No build step, package installation or Quarto project is required. Clone the repository and serve its root:

```sh
git clone https://github.com/chichacha/pento-lab.git
cd pento-lab
python3 -m http.server 8000
```

Open [http://localhost:8000/](http://localhost:8000/) in a modern browser with WebGL support. Opening files directly via `file://` is not supported because the app fetches JSON, GLB files and JavaScript modules.

Three.js is loaded from jsDelivr (pinned to 0.170.0), and Google Fonts provides optional typography. An internet connection is needed for those external resources. The models and puzzle data are served from this repository.

## Publish

The live site is [shonan-mlab.com/prom](https://shonan-mlab.com/prom/). **Every push to `main` publishes automatically**, including merged pull requests, through [the deploy workflow](.github/workflows/deploy.yml). Work on a branch and check it locally before merging.

- The repository root is the site root. There is no build step.
- Only web files tracked by Git are uploaded: HTML, CSS, JavaScript, JSON, GLB, images, fonts (WOFF2), MP4 and PDF. File and folder names may use only letters, numbers, `-` and `_`, plus the file extension. Other files are skipped and listed as a warning in the workflow run.
- The `blender/` folder is never published.
- After uploading, the workflow checks that the live homepage matches this repository.
- It needs the `SAKURA_DEPLOY_KEY` repository secret. To publish again without a new commit, run the workflow manually from the **Actions** tab.

All internal links and runtime asset paths are relative, so the site also works from another folder or host. The social preview tags in each page are the exception: they use the full shonan-mlab.com address.

## Visitor statistics

Page visits and store-button taps on the Apps page are counted with [GoatCounter](https://pentolab.goatcounter.com), without cookies. The code is at the end of `js/menu.js`, so every page with the menu is counted. Only shonan-mlab.com is counted, not local previews. To leave out your own visits, open <https://shonan-mlab.com/prom/#toggle-goatcounter> once in each browser; opening it again turns counting back on.

## Repository structure

```text
pento-lab/
├── index.html              # Entry point
├── models.html             # Character gallery
├── town.html               # Pento Town image and film gallery
├── apps.html               # Pentomino Puzzle Series apps
├── castles.html            # Pento Castles campaign page
├── puzzle.html             # Hint Gallery
├── gomasu_utility_2d.html  # PentoFigure
├── gomasu_utility_3d.html  # PentoStack
├── box.html                # Paper puzzle and boxes to print (not in the main navigation)
├── toolbox.html            # Prop gallery (not in the main navigation)
├── discovery.html          # Four secret discovery activities
├── js/
│   ├── models.js           # Page scripts, named after their page
│   ├── town.js
│   ├── puzzle.js
│   ├── toolbox.js
│   ├── dice-game.js        # “The secret of the dice” game for the Toolbox dice
│   ├── discovery.js
│   ├── discoveries.js      # Secret character entrances and tool links
│   ├── discovery-activities.js  # U, W and F grid activities
│   ├── route-guests.js     # On-demand guest-character previews in W’s notebook
│   ├── toolbox-framing.js  # View-specific motion envelope fitting
│   ├── scene.js            # Shared Three.js scene and asset loading
│   ├── studio-tools.js     # Shared folder destination and artwork preview
│   ├── pento-placement.js  # PentoStack grid collision and placement
│   ├── pento-layers.js     # PentoStack sliced floor-plan diagrams
│   ├── pento-framing.js    # PentoStack camera-space artwork fitting
│   ├── pento-animation.js  # PentoFigure timeline, framing and GIF encoding
│   └── i18n.js             # Bilingual UI, state and translation helpers
├── css/
│   ├── studio.css          # Homepage
│   ├── style.css           # Characters, solutions, town, Toolbox and Discovery
│   ├── town.css            # Pento Town, and its sign on the character page
│   ├── props.css           # Toolbox, Discovery and dice control
│   ├── utility.css         # PentoFigure and PentoStack
│   ├── menu.css            # The menu at the top of every page
│   └── i18n.css            # Language switch styling
├── brand/                  # Every version of the logo (SVG and PNG, and 3D in logo-3d/)
├── web/                    # Browser tab and home-screen icons
├── docs/
│   └── pento-town-stories.md # Editorial episode guide and YouTube copy
├── scripts/
│   └── sync-town-episodes.py # Refresh the town gallery episode entries
├── blender/
│   └── scripts/            # Blender scripts behind the 3D artwork (not published; see its README)
└── data/
    ├── town.json           # Town gallery and generated episode entries
    ├── short-story.json    # Bilingual story catalogue and YouTube copy
    ├── town-images/        # Optimized town renders
    ├── home-images/        # Homepage card pictures, and the twelve characters
    ├── characters.json     # Bilingual names and stories, colours, orientations
    ├── props.json          # Prop IDs, bilingual names and model paths
    ├── props-models/       # Sixteen Blender GLB exports
    └── models/
        ├── F.glb … Z.glb   # Twelve individual character models
        ├── puzzle.glb     # Clickable character board
        ├── kit.glb        # Reusable cubes, faces and letters
        ├── hints.json     # 24 partial boards; six fixed pieces per hint
        └── solutions.json # Original full 6 × 10 layout source (not loaded by the Hint Gallery)
```

## Data and design

- The original GLB character sculptures, props and materials were exported from Blender. The scripts that make them are described in the [Blender scripts guide](blender/scripts/README.md).
- The Season 2 film appears above the hints. Set `youtubeId` in `data/hint-film.json` to the uploaded video's 11-character YouTube ID. Until it is set, the preview shows “Film coming soon” without an inactive player. The temporary screenshot is cropped in CSS to hide the surrounding browser chrome; when replacing it with an official 16:9 thumbnail, change `poster` and set `posterCrop` to `false`.
- The Hint Gallery loads only `data/models/hints.json`: 24 distinct partial boards with six fixed pieces and independent canonical shapes for the six loose pieces. The unplaced pieces are scaled down for display, not placed in their solution coordinates. Visitors place the loose pieces by mouse, touch or keyboard; a hint is finished when all twelve fit, so any valid arrangement counts and no answer is stored in the page. `puzzle.html#7` opens hint 7. Two dice from `dice.glb` sit under the board; selecting them is a hidden way into `toolbox.html#dice`. The dice button rolls them across the board and shuffles between hints (the hint changes at once for visitors who prefer reduced motion); no complete solution, solution number or app level is shown. To maintain the gallery, keep the published hint file limited to partial layouts.
- The original `data/models/solutions.json` is retained as a source file for now. It is not fetched by the Hint Gallery, but remains publicly accessible in the repository and can be served directly by the existing deployment workflow. Removing public access requires a separate source/deployment cleanup (including any existing server copy and repository history).
- Choosing the dice in the Toolbox offers a short game, “The secret of the dice”: Mike (the white die, with a rose for a microphone) asks who is opposite, children notice that each pair makes 7, and the smile of Go-chan (the pink die) turns out to be the missing 5. The pictures ask the questions, so it can be played without reading: a “?” hides behind the die, the answers are dice faces, and a wrong sum makes the dots count themselves. All its words, in both languages, are at the top of `js/dice-game.js`.
- The shared loader caches character and prop GLBs separately by asset path and loads them on demand. The Toolbox loads its selected prop and plays its embedded GLB animation in a loop, with play/pause and manual orbit controls. Scroll the mouse wheel or pinch to zoom; with the 3D viewer focused, use + / − to zoom and Home to restore the initial view. Each tool’s oriented mesh bounds are sampled throughout its animation. The viewer fits the projected motion envelope to the current viewing angle and viewport, so its default framing is tight without clipping the performance; visitors who prefer reduced motion can start playback manually. On entry, each Discovery loads only its host character and matching tool(s) for the optional 3D preview. All four activities use cells from characters.json and work without WebGL. U compares the one-square widths with an optional on-screen unit ruler, then supports dragging or tapping the square into the gap. W draws and records the six shortest right/down routes on a notebook grid with a pencil marker. Each route is matched against the character designs under all rotations and reflections: two paths each match V, W and Z. Finishing a route reveals its character’s name and color, and the first route matching V or Z unlocks a guest card with an on-demand 3D preview and a link to that character’s profile. Clearing the collection hides the guests again. F collects the eight distinct rotations and reflections, with a quarter-turn angle guide and a separate row for each side. Flipping F turns it over about the horizontal axis (top and bottom exchange, columns stay the same). Collections are kept for the current visit only, and can be cleared using the activity controls. The original discovery.html remains X; #U, #W, and #F select the new experiences.
- Piece identity comes from the pentomino letter in the data rather than the position of an entry in the JSON array.
- The illustration tools automatically load the shared kit and use stand-in pieces if the asset is unavailable. Both support browser downloads, plus writing directly to a user-selected folder on compatible browsers.
- The menu on every page comes from the list at the top of `js/menu.js`. Add, rename or reorder pages there, in both languages.
- The logo at the top and bottom of every page is `brand/logo-horizontal/pento-lab-horizontal-navy.svg`, added by `js/menu.js`. `brand/` holds every version of the logo. `web/` holds the browser tab and home-screen icons, linked from each page’s `<head>`; copy those lines into any new page.
- To edit the language copy, see `js/i18n.js` for static text, `Pento.set` calls for changing UI messages, and `data/characters.json` for the character profiles. The homepage repeats the twelve names and quotes in `index.html`, so change them there too.

## Origins

Pento Lab grew out of a childhood spent playing with a wooden pentomino puzzle made by my dad. The twelve pieces were familiar fixtures in our home — except when my younger sister hid one. Years later, I gave those familiar shapes names, faces and personalities.

The site is an independent creative companion to my dad's [Pentomino App Series at Shonan M-Lab](https://shonan-mlab.com/info/). His [Pentomino Quest preface](https://shonan-mlab.com/info/preface.html) explores the mathematics and puzzle-making behind the series.

The earlier web experiment lived in the [original project repository](https://github.com/chichacha/psychic-pento-guacamole) under the internal codename Gomasu.

## Paper kits

`data/box-kit/` holds the printable kits. Three scripts make them, so don't edit the files by hand:

1. `scripts/trace-box-faces.py` traces the faces from the character models and pictures the scissors and glue. It runs in Blender, and is only needed again if the characters change.
2. `python3 scripts/make-box-kit.py` works out the glue tabs and the numbers, then saves the SVGs and PDFs. The PDFs need Google Chrome. `SQUARE` and `TAB` near the top are sizes in millimetres.
3. `python3 scripts/make-puzzle-kit.py` draws the pentomino puzzle with the same tools. It checks that every starter set can be solved and that no pieces touch. Keep the pieces spread out: packing them into a rectangle would give away a solution.

To show the film on `box.html`, put its YouTube ID in `data/box-film.json`. Until then the page shows `images/box-film.jpg` with “Film coming soon!”. That picture and the sharing picture `images/og-box.jpg` both come from the film’s thumbnail.
