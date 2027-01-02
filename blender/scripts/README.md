# Pento Lab Blender scripts

These scripts make the 3D side of [Pento Lab](../../README.md): the characters and props on the website, Pento Town, and the thumbnails, short videos, stickers, magnets and blueprints around them.

Each script is a single file that adds its own tab to Blender's sidebar. There is nothing to install.

## Which script do I need?

| I want to make… | Script | Sidebar tab |
| --- | --- | --- |
| The twelve characters, puzzle board, website models, YouTube banner and profile pictures | [`pento_char.py`](pento_char.py) | Characters |
| Sixteen maths and stationery props, still or animated | [`math_props.py`](math_props.py) | Pento Props |
| The Pento Lab logo in 3D, still or animated, for films and .glb files | [`pento_logo.py`](pento_logo.py) | Pento Logo |
| Link-preview (Open Graph) images for the website | [`pento_og.py`](pento_og.py) | Pento OGP |
| Vertical videos for YouTube Shorts and Instagram Reels | [`pento_reels.py`](pento_reels.py) | Pento Reels |
| The widescreen film "Who will this box become?" for YouTube and the website | [`pento_box_film.py`](pento_box_film.py) | Pento Box |
| Pento Town: maps, stills and single town pieces | [`pento_town_merger.py`](pento_town_merger.py) | Pento Town |
| The drone-flight opening movie over the town | [`pento_town_intro.py`](pento_town_intro.py) | Pento Intro |
| Architect's blueprints of the twelve homes, or of any object | [`blueprint_me.py`](blueprint_me.py) | Pento Blueprint |
| LINE stickers | [`line_stickers.py`](line_stickers.py) | Pento Stickers |
| Printable fridge magnets | [`fridge_magnet.py`](fridge_magnet.py) | Pento Magnets |

[`pento_town.py`](pento_town.py) is the earlier version of `pento_town_merger.py`. See [Pento Town](#pento-town) before using it.

## Quick start

You need Blender. Most scripts were written for 5.2 LTS, and all of them also load in 5.3. `pento_char.py` is written for 4.2 LTS and later, and `pento_reels.py` for 4.5 LTS and later.

1. **Save your `.blend` file first**, for example in `blender/scenes/`. Output folders are relative to it.
2. Open the **Scripting** tab, choose **Open**, pick a script, and press **Run Script**.
3. Move the mouse over the 3D Viewport, press **N**, and click the script's tab.
4. If the panel has a **Repo folder** setting, check that it points to `pento-lab` (the folder containing `index.html`). It fills itself in when the script or `.blend` is inside the repository. It is needed to load the characters.
5. Press the **Build** or **Draw** button, adjust anything you like, then render, save or export.

Run the script again each time you reopen the `.blend`, unless you have registered it to run on load.

> **Use a new `.blend` for `pento_char.py`.** It builds the characters as soon as you run it. The other scripts only add their tab and wait.

### Good to know

- **Build replaces manual changes** in the scene or drawing it builds. The render and save buttons normally keep your work as it is. The exception is `pento_char.py`: changing a setting or exporting rebuilds the characters, and only **Render scene as it is now** in its YouTube Studio panel keeps manual changes.
- **Colours, words and maps are meant to be edited.** Look for `EDIT ME` near the top of each script, then run it again.
- **Output goes next to the `.blend`** in a subfolder such as `og/` or `reels/`, unless you choose another folder.

## How the pieces fit together

```text
solutions CSV ──► pento_char.py ──► data/models/*.glb, solutions.json ──► website
                                           │
                                           ├──► pento_og.py
                                           ├──► pento_reels.py
                                           ├──► pento_box_film.py
                                           ├──► line_stickers.py
                                           ├──► fridge_magnet.py
                                           └──► pento_town_merger.py ──► pento_town_intro.py

math_props.py ──► data/props-models/*.glb ──► website
pento_logo.py ──► brand/logo-3d/*.glb
blueprint_me.py ──► drawings, home data (JSON + CSV)
```

The models are already in this repository, so you only need `pento_char.py` when you want to change the characters. `math_props.py`, `pento_logo.py` and `blueprint_me.py` work without any other files.

## The scripts

### Characters: `pento_char.py`

Choose a character and change its face, accessories, prop and pose, or adjust the plaster look for everyone.

| Button | Saves | Default folder |
| --- | --- | --- |
| Export GLB files | `F.glb` … `Z.glb` and `puzzle.glb` | `models/` |
| Export kit + solutions | `kit.glb` and `solutions.json` | `models/` |
| YouTube Studio panel | Banners and profile pictures, JPG (or PNG if transparent) | `youtube/` |

**Build puzzle / animation** and **Export kit + solutions** need a **Solutions CSV**, which is not in this repository. It must have the columns `Group number`, `Level` and `Answer`.

### Props: `math_props.py`

Pencil, eraser, ruler, two set squares, protractor, compass, notebook, paper clip, soroban, dice, calculator, magnifying glass, scissors, glue stick and sharpener. Tick **Animated** for a looping routine.

- **Add this prop** puts it at the 3D cursor. **Build a stage for this prop** makes a separate scene with a camera and lights.
- **Export all as GLB** saves one file per prop in `props/`. **Render frames** saves numbered images in `prop_frames/`.
- Props match the scale of scenes made by `pento_og.py` and `pento_reels.py`. Add them last, because rebuilding those scenes removes them.

### 3D logo: `pento_logo.py`

The logo with real depth and soft edges, in one line, two lines or only the P, and in navy or white. Tick **Animated** and it builds itself in 4.5 seconds: the cubes drop in, the smile lands last, the letters pop up, and the smile jumps for joy.

- **Add the logo** puts it at the 3D cursor of the scene you are in. Move or resize the empty called "Pento Logo" and everything comes along.
- **Build a stage** makes a scene called "Logo" with a camera and lights. **Render** saves numbered PNGs in `logo_frames/`. Tick **See-through background** before building to lay the logo over a film.
- **Export all as GLB** saves 12 files in `logo/`: every shape in both colours, still and animated. Finished copies are in [`brand/logo-3d/`](../../brand/logo-3d).

Colours, depth and timing are under `EDIT ME`.

### Link-preview images: `pento_og.py`

Makes 1200 × 630 JPGs, with three variations for each of the five main pages and a spare page with your own title. Text can be English or Japanese. Files are saved as `og/og-<page>-<variation>.jpg`.

The sculpture and picture variations can also use your own PentoStack or PentoFigure project JSON.

### Vertical videos: `pento_reels.py`

Makes 1080 × 1920 animations:

- Puzzle solves itself
- Meet the twelve
- Featured character
- Stack a sculpture
- Build a picture
- Solutions shuffle

**Render frames** saves numbered images in `reels/<reel>/`, not a finished video. Join them in Blender's Video Editor or another video editor. **Skip frames already saved** lets you continue an interrupted render, but turn it off after changing a scene or the old frames will stay.

### Box film: `pento_box_film.py`

Makes a 1920 × 1080 film of about two minutes. A box without a lid is five squares, so it opens flat into a pentomino. Mike the die hosts: eight of the twelve friends can be a box (F, L, N, T, W, X, Y, Z), and Uncle Straight shows why the others can't. Before each box opens there is time to guess, then a 3-2-1: `THINK` near the top of the script sets how long.

1. **Build the film** makes a scene called "Box film". Press Space to watch it.
2. **Test pictures** saves 12 small pictures in `box_film/test/`.
3. **Render the film** saves every frame in `box_film/frames/`. Press Esc to stop and press it again to continue. After changing the film, turn off **Skip pictures already saved**.
4. **Make the video** joins them into `box_film/who-will-this-box-become.mp4`, with music if you chose a file.

5. **Build the thumbnail** makes a separate scene, "Box thumbnail", for YouTube's cover picture. Move things as you like, then **Render the thumbnail** saves `box_film/thumbnail.jpg` with Cycles.

Words can be Japanese, English, both or none. They are in `WORDS` and `NAMES` near the top of the script.

### Pento Town

**Use `pento_town_merger.py` for new work.** It has everything in `pento_town.py`, plus more pieces, the "Two sisters' island" map, scenes for episodes 1 to 7, and export of a whole map. Both use the same **Pento Town** tab, so run only one per Blender session: the last one you run replaces the other.

1. Choose a **Map** and press **Build the map**.
2. Pick a camera under **Shots**, then a time of day.
3. Press **Render this still** or **Render every shot**. Images go in `stills/`.

| Button | Saves in `town/` |
| --- | --- |
| Export every piece | One `.glb` per piece and colour, plus `town.json` |
| Export this map as one file | The whole map as one `.glb` |

**Sister's folder** is optional. It mixes in another set of models, arranged as `Name/v01/Name_v01.glb`; those files are not in this repository and are only read, never changed. Without a **Repo folder**, simple stand-in characters are used.

The exported `town.json` describes the 3D pieces. It is **not** the website's `data/town.json` gallery file, so don't copy it over that one.

The maps are text: one character is one tile, and the key is above `ISLAND` in the script.

### Opening movie: `pento_town_intro.py`

Adds a flying camera, moving cars, balloons and a title to a finished map. "Two sisters' island" suits it best.

1. Run the town script and build a map.
2. Run this script in the same file and press **Make the opening**.
3. Try **Quick look**, then **Render the movie**. Both save an MP4 in `movie/`.

If you rebuild the map, make the opening again. Picture size and time of day come from the Pento Town tab.

### Blueprints: `blueprint_me.py`

- **Draw this home**, **Draw the cover**, or **Draw the whole set** (cover and twelve homes).
- **Draw what I selected** turns any object in your scene into a blueprint.
- Paper sizes cover 4K wide, vertical video, Instagram post, A4 and A3. Text can be Japanese, English or both.
- Tick **Draw itself** before drawing for an animation, then use **Render frames**.

Drawings are saved as PNG in `blueprints/`. **Save home data** writes `pento_homes.json`, `pento_homes.csv` and `pento_rooms.csv` to the same folder. A copy of the JSON is kept here as [`data/pento_home.json`](data/pento_home.json) (note the singular name); the website does not use it yet.

### LINE stickers: `line_stickers.py`

Thirty-two stickers in Japanese or English, plus the main and tab images. Edit the words and poses in the `STICKERS` list. LINE accepts sets of 8, 16, 24, 32 or 40.

**Save all stickers + ZIP** saves the PNGs and `line_stickers.zip` in `stickers/`.

### Fridge magnets: `fridge_magnet.py`

Letter or A4 sheets with the twelve characters, six flipped twins, speech bubbles and a 6 × 10 play board. **Save for printing** writes these to `magnets/`:

- `pento_magnets.pdf`: print at 100% ("actual size"), never "fit to page"
- `cut_1.svg`, …: cutting lines in real millimetres
- `page_1.jpg`, …: the individual pages

> **Safety:** use flat, flexible magnet sheet. Do not glue small, strong magnets to the back. They are very dangerous if a child swallows them.

## Updating the website

Exports do not change the website until you copy them into place:

| Export | Copy to |
| --- | --- |
| `models/*.glb`, `models/solutions.json` | `data/models/` |
| `props/*.glb` | `data/props-models/` |
| `logo/*.glb` | `brand/logo-3d/` |
| A chosen `og/og-<page>-<variation>.jpg` | `images/og-<page>.jpg` |
| Town stills, resized for the web | `data/town-images/`, with an entry in `data/town.json` |

Then [run the site locally](../../README.md#run-locally) and check it before committing.

## Folders

```text
blender/
├── scripts/      # These scripts (in Git)
│   └── data/     # Exported home data
├── scenes/       # .blend files (ignored by Git)
└── renders/      # Images, videos and exports (ignored by Git)
```

`scenes/` and `renders/` exist only on your computer, so back them up separately.

## Troubleshooting

| Problem | Try this |
| --- | --- |
| "Save the .blend first" | Save the file, or choose an output folder that is not relative to it |
| "data/models/kit.glb was not found" | Set **Repo folder** to `pento-lab` itself |
| The tab is missing | Press **N** with the mouse over the 3D Viewport, and check that the script ran without errors |
| Colours are not showing | Switch the viewport to Material Preview or Rendered |
| "Build a map first" in Pento Intro | Build a map in the Pento Town tab, and stay in that scene |
