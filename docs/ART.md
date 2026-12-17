# MĒTIS art and sources

The field guide uses three distinct sources of spatial information. Always read the layer name and the cue.

- **Riot map.** Unmodified [Map 11](https://ddragon.leagueoflegends.com/cdn/16.11.1/img/map/map11.png) from Riot Games [Data Dragon](https://developer.riotgames.com/docs/lol#minimaps). The official minimap is a simplified 512 × 512 image. The replay layer registers it using [community map bounds](https://hextechdocs.dev/map-data/) of (−120, −120) to (14,870, 14,980). Background landmarks can differ across patches. Distance checks run entirely in game coordinates.
- **Terrain survey.** The topographic reference uses [Gao et al.](MOVEMENT.md) navigation cells, building sites and fixed objective locations. It illustrates gaps in sampled positions. Its elevation is artistic. MĒTIS never calls these samples a collision map or uses the shape to resolve a replay.
- **Illustrated relief.** [Angled](../metis/public/board.webp), [overhead](../metis/public/survey.webp) and [river detail](../metis/public/ocean.webp) orthographic views of the same model, computed from the terrain survey. Building markers are fixed geographic references and do not indicate which structures still stand. The LCS broadcast notes locate approximate groups by hand. The base image does not carry player observations. All labels, arrows, assignments and observations are rendered separately by the app. A route specifies a destination and group split. It promises no path or timing.

## Identity

The mark is a hand-coded geometric owl in [mark.svg](../metis/public/mark.svg). [Bodoni Moda](https://github.com/indestructible-type/Bodoni) sets the display type. [Hanken Grotesk](https://github.com/marcologous/hanken-grotesk) sets body, control and game text. [IBM Plex Mono](https://github.com/IBM/plex) sets instrument scales. See the bundled [font licenses](../metis/public/fonts/).

## Riot Games static assets

The six champion sheets use Data Dragon 16.24.1. The [base loading portraits](https://developer.riotgames.com/docs/lol#champion-loading-screen-assets) are unversioned, captured for 21 unique champions on the eight frozen scouting lists, plus Ornn and Aurora from two visible-role studies. The 48 unmodified [champion splash images](https://developer.riotgames.com/docs/lol#champion-splash-assets) cover all 37 distinct top choices from the two models in the [ban replay](RELEASE.md) and 11 additional champions from the June last-pick study. The image URLs are unversioned. `tools/riot_assets.py` pins all SHA-256 values and writes `riot/gallery.js`. The Vi and Ashe illustrations are the same base-skin assets as any other decision. No image or artwork choice enters a historical score. The local judge build needs no Riot key and requests no external assets. Recheck the licenses and [registration requirements](https://developer.riotgames.com/policies/general) before any public use.

```sh
python3 tools/riot_assets.py /tmp/metis-riot-cache --fetch --check
```

An existing cache also works offline without `--fetch`. The script verifies file digests before use. If an unversioned file changes, the check fails and a new review is needed. The app can still use the pinned copy. Riot assets remain the property of Riot Games and are separate from the public data adaptations and code license. [Full credit](../metis/open/NOTICE.md)

## Rebuild the field

The scene is a procedural Blender rendering. The XY plane uses 100 game units per scene unit. The survey contains 12,944 occupied navigation cells. Pillars use building coordinates in the public manifest. Each pair of Nexus towers there is summarized by one position. Roads, water, Nexus centers, pit architecture, vegetation and relief are drawn for legibility. This is an original interpretation of published coordinates. Reuse is subject to the [data adaptation license](../metis/open/NOTICE.md). The browser layers run entirely from the three bundled WebP files.

After following the [movement download](MOVEMENT.md), the following isolated Python 3.11 environment reproduces the scene. The pinned render was made with Blender 4.3 Cycles on Apple Silicon. Pixel-level results may vary between processors and denoisers.

```sh
python3.11 -m venv /tmp/metis-model
/tmp/metis-model/bin/python -m pip install bpy==4.3.0 numpy==1.26.4 scipy==1.14.1
/tmp/metis-model/bin/python tools/relief.py /tmp/metis-movement /tmp/board.webp --width 2400 --grid 600 --samples 28
/tmp/metis-model/bin/python tools/relief.py /tmp/metis-movement /tmp/survey.webp --width 1500 --grid 600 --samples 20 --overhead --threads 2
/tmp/metis-model/bin/python tools/relief.py /tmp/metis-movement /tmp/ocean.webp --width 1920 --grid 832 --samples 32 --pit
/tmp/metis-model/bin/python tools/relief.py /tmp/metis-movement /tmp/infernal.webp --width 2160 --grid 896 --samples 32 --infernal
```

## Earlier concept study

The built-in image generation tool produced a concept study saved privately as `artifacts/relief-concept.png`. It informed the material and lighting design. The final product uses the Blender geometry above. The concept is excluded from the judge package. The only input to that study was the following text.

```text
Use case: stylized-concept
Asset type: landscape 3:2 ultra-detailed physical miniature photographed as a museum print for a hand-crafted competitive strategy atlas, with no labels or graphic overlay.
Primary request: an extraordinary finely carved single diamond-shaped topographic island relief of a three-lane fantasy battlefield, dramatically suspended in an almost black ink-blue void, viewed from very high above at a modest tilt, north corner up. Exquisite hand-built model in translucent dark lapis and blue-green verdigris slate, pale chalk and tiny detailed gold-inlay architectural elements. Make it a legible specific place, a sculptor's masterpiece.
Composition is critical. The terrain fills 89 percent of the width, 78 percent of the height. Show the whole raised diamond at center with a faint jagged coastline and the full four corners visible. The TOP and BOTTOM vertices house two little intricate ancient fortresses, the upper with a few lit amber windows, lower with porcelain-white spires. A broad luminous silver-blue winding river runs HORIZONTALLY from the left vertex to the right vertex at approximate mid-height and separates both sides. Two small half-round open stone craters are carved in opposite banks of the river one third and two thirds across, like sunken amphitheaters. Three clear delicate pale sandstone roads depart the lower fortress and meet again at the upper fortress. One road goes straight up the vertical center over a tiny bridge, one traces the outer two edges on the left, one the opposite two on the right. Tiny slender sculptural watchtowers along each road. Within each quadrant between the roads lie maze-like curved rocky outcrops, cliffs and hundreds of minute dark conifer trees. Use an aerial near-orthographic angle, no sky, no horizon. No symmetry of the micro detail. Rich legible landscape relief.
Light: raking late sunlight glints on the tall eastern ridge and tree tops, delicate gold edge of a cliff catches the light. Deep subtly reflective teal water. Totally crisp high contrast macro details and distinct tactile materials with well-separated silhouettes. Obsidian matte shadows fall into the deep midnight navy background, only sparse blue atmospheric wisps beyond the island; outer 5 percent are an empty uniform ink field. A premium art book lithographic reproduction with very fine film grain.
Absolutely no letters, text, typography, markers, graphics, UI, compass, arrows, border, stand, title, watermark, characters or figures. No logos, low poly, plastic, lava, toy aesthetic, giant building in the center, waterfalls, neon sci fi or glowing fantasy magic. It is a tangible original crafted landscape.
```

## The Infernal study

[The Infernal plate](../metis/public/infernal.webp) uses the same survey, an orthographic close view and a new bronze tabletop sculpture. [The casting code](../tools/dragon_plate.py) sweeps a tapered neck and tail along a spline and spans the wing joints with curved enamel sheets. It adds scales, claws, brass edges and warm lamps to the registered pit. The miniature identifies the objective. Its size, stance, facing, lighting and terrain detail carry no claim about collision, line of sight, hitboxes or the exact Worlds rift. No broadcast image or game mesh was used. The bundled WebP's SHA-256 is `82eccfca59c934ce968ef380d1bc8c98cf488f1959c06b5e8e66908ef76130e9`. Render coefficients, hardware and denoiser versions can change pixels.
