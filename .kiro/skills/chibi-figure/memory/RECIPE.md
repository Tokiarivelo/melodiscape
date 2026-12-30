# Recipe: from one picture to a figure that fights, step by step

For any agent, with no memory of the sessions before. Followed for generations 9 to 15. Every command was run as written; times are on 4 cores, 15 GB, no graphics card. The why is in `../SKILL.md`, `../DIAGNOSIS.md` and the
skill `chibi-animate`; a symptom: `python3 ai/memory.py find WORD`. Replace `gen15`, `landy` by yours. A test checks that every script named here exists.

```
R=/home/user/melodiscape            the repository
AI=$R/.kiro/skills/chibi-figure/ai      AN=$R/.kiro/skills/chibi-animate
PY="$HOME/.venvs/bpy/bin/python -W ignore"
W=<scratch folder>/gen15            everything heavy goes here, never in the repository
```

## 0. The machine, once (20 minutes, 12 GB)

| For | Install |
|---|---|
| Modelling (`$PY`) | `uv venv -p 3.13 ~/.venvs/bpy && uv pip install -p ~/.venvs/bpy/bin/python bpy pillow numpy scipy scikit-image "rembg[cpu]"` (bpy 5.3.1) |
| TripoSR | `git clone https://github.com/VAST-AI-Research/TripoSR` (commit 107cefd), then `uv venv -p 3.12 ~/.venvs/tsr` with `torch==2.5.1 torchvision==0.20.1 omegaconf einops "transformers<4.50" trimesh huggingface-hub imageio xatlas scikit-image`. torchmcubes and rembg are not needed: `ai/run_tripo.py` has stand-ins. Weights: `stabilityai/TripoSR` and `facebook/dino-vitb16` |
| Drawing on this machine | `uv venv -p 3.12 ~/.venvs/sd` with `torch==2.5.1 diffusers==0.31.0 transformers==4.46.3 peft==0.13.2 accelerate==1.1.1`. Weights: `Lykon/dreamshaper-8` (fp16), `latent-consistency/lcm-lora-sdv1-5` |
| Viewer pictures, arena | `npm i esbuild` in a scratch folder, then `export ESBUILD=.../node_modules/.bin/esbuild`; playwright and Chromium; `pnpm install` in the repository (for three) |

Once the weights are there: `export HF_HUB_OFFLINE=1`.
**Memory: one heavy program at a time.** Two TripoSR, two image generators or two Cycles renders kill the session. TripoSR takes 38 s alone, 209 s beside a build. Anything over 100 s: in the background with a log.

## 1. Before drawing: whose picture, which pose

1. Find the picture on disk (a picture pasted in the chat may not be there: ask). **Look at it large.**
2. Whose is it? An advertisement or a licensed character: the picture, its cut-out and its panels stay out of git; the README says "not MIT" (gen14, gen15). A real person: only at their request; a real child: no fight, no wardrobe (gen8).
   "Like" a known hero, series or dragon: an original from the archetype; none of its names, costumes, moves or pictures (gen13, gen15).
3. Write down: angle of the head and the body, where each eye looks, shoulders, hips, arms, feet. This becomes `brief.json` (step 5).
4. What is missing? Only a bust, a hidden hand, crossed arms: draw it first (step 2). Never model from an imagined sentence.
5. Need to see real things (a coat, a dragon)? Free photographs with their licence (picture sites are often closed to a cloud session, this one is open):
   `$PY $AI/photos.py lists $W/ph dragon`; `$PY $AI/photos.py find $W/ph dragon --with "temple|shrine|bronze"`; open `sheet0.jpg`; `$PY $AI/photos.py keep $W/ph references/gen15-landy/src/photos 30=fountain 105=shrine`.

## 2. The drawing (skip when a whole figure is given)

One page: 1024 x 1280, middle at x 536, soles at y 1205, one pixel = one unit of the model. Head about 45 % of the height.
1. `src/sketch.py` with `ai/sketch.py` (`Sketch.shape`, `line`, `oval`): lit rounded shapes on the scouts' body (gen12), so that their joints and hands serve again. Example: `references/gen15-landy/src/sketch.py`.
2. `~/.venvs/sd/bin/python $AI/refine.py jobs.json` (50 s a picture): four variants, strength 0.42 and 0.50, seeds 3, 5, 8, 11, 640 x 800, 10 steps. Over 0.6 it invents. Prompt: "chibi vinyl figurine of ..., white background". Example: `references/gen15-landy/src/jobs.json`.
3. Look at the four, join the best parts by masks (`src/assemble.py`), refine once more at 0.24 (`src/jobs2.json`). Result: `drawing.png`.

## 3. Cut out, and lay on the page

`$PY $AI/cutout.py drawing.png $W --name cut` gives `cut_ref_cut.png` and a check on magenta: look at it (hair, gaps between the legs). A small picture is enlarged four times (Lanczos) before.
Several figures in one picture: crop one first. Then scale and move so that the soles are at 1205 and the middle at 536; save the same on white as `panel.png`: both files share one frame from now on.

## 4. TripoSR, always, before modelling

`TRIPOSR_DIR=... OMP_NUM_THREADS=2 ~/.venvs/tsr/bin/python $AI/run_tripo.py $W/cut.png $W/tripo --res 256`. Keep `raw.obj` and `raw.glb` untouched.
Look at it from 0, 45, 90, 180 degrees (the lower row of the sheet of step 9). Take from it: how thick the hair, the skirt, the trunk are, how the back goes. Never the face, never a prop it invented.

## 5. The brief

`references/<gen>/brief.json` (copy `references/gen13-vavahady/brief.json`): `views` with the angle each is really drawn at (`morpho.tilt`, `morpho.angles`; drawn here: known), `pose`, `triposr`, `imagined` face, quarter, side, back
(TripoSR's mesh turned straight, replaced at the end by renders of the model). `$PY $AI/morpho/brief.py references/<gen>/brief.json` must say "complete".

## 6. The face, read and not guessed (the longest part: one to two hours of care)

1. Enlarge the head alone to 768 x 768 (picture H); write the corner and the factor down: `HO`, `HZ` in the module (gen15: corner 280, 72, factor 1.5).
2. One picture a feature: `$PY $AI/grid.py H.png eye.png 160 430 340 570 --times 7 --step 10`. Each eye alone, each brow, the mouth, the nose, each ear. Keep the picture under 1600 pixels wide, or it is shrunk before you see it.
3. Write the points in the order of the outline: `lid` (the opening), `lash` (its outer edge, with the flicks), `crease`, `iris` (x, y, two radii), `pupil`, `lights`, `brows`, `mouth.line`, `lips`, `nose`, `blush`. A corner: the point twice.
   File: `ai/morpho/cast/gen15-face.json`, written by a small script kept in `src/face.py`.
4. Colours are read on the picture too (iris top and low, rim, lash, brow, lips).
5. `cast/traced.py` lays all this on the head: eyeball under real lids, lash, crease, brows and mouth as thin parts of their own.

**A photograph of somebody (gen18)**: read `../RESEMBLANCE.md` first. In short: write the five to seven signs that make the person; find the photograph's camera (turn, height, lean), turn the points back, keep the shares of the profile as they are and enlarge only the eyes
(`references/gen18-nofy/src/face.py`); lay that face over the refined drawing (`src/repaint.py`); class `Profiled` of `cast/gen18.py` for the middle line; and at every round, beside the photograph:
`$PY -m morpho.photoangle $W/look.blend $W/likeness.png --photo $W/ref_face.png --az -72 --el 2 --roll -13 --more=0,0,0/-45,2,0` (the result stays in the scratch folder).

## 7. The model: `ai/morpho/cast/gen15.py` and `gen15_wear.py`

Start from the closest module: gen12 (body, joints, hands, trousers), gen13 (coat), gen14 (fur, long tails, onesie), gen15 (skirt, wide sleeves, sword), gen11 (headphones, hoodie).
Units: pixels of the page, x right, y depth (front negative), z up from the soles. Tables of numbers on top, one function a part.

1. **Skull** (`BALD`: height, half width, front, back, roundness), then neck and ears. Only `FACE.skin_field`, neck and ears are joined into the skin: with the lids in it, the upper lid covers the iris.
2. **Hair**: a dark cap under it, then locks (`lock_field`) with their roots 15 units under the surface. A fringe lies on the skull's dome, blended by height, or it stands like a visor. Points along a lock by its length, or beads show.
   Colour by height or by lock; painted threads show teeth: real thin locks.
3. **Body and clothes** (`gen12`'s trunk, `lathe`, `column`, `hip()`, `sheet`): every garment is its own shell, its borders are ribbons. Two layers at one height shimmer: 2 units apart.
4. **Names decide everything after**: `head eye_l eye_r lash crease brow_ mouth hair hat_ top_ bottom_ shoes_ gloves_ hand_ prop_r plinth`. The wardrobe, the skeleton and `--only` select by the beginning of the name.
5. **Hands**: open, away from the body. A thing held: a closed hand round it.
6. Materials: `cotton`, `toyskin`, `toyhair`, `toyeye`, `gold`, `leather`, `paint`, `rubber`. `lacquer` mirrors the studio: no black cloth in it.

Build and look, coarse then fine (never under 0.6: thin parts vanish):
`cd $AI; $PY -m morpho.parallel gen15 $W/look.blend --fine 0.7 --shots draw,face,face_quarter,face_side,head_back --res 560` (2 to 3 minutes);
a head cut in many lists: `--at_once 4 --split "head,eye|hat|hair_r|hair_l|..."`, then `--again 2` for one list only (20 s; the line for gen18 is on top of `cast/gen18.py`); one part alone: `$PY -m morpho.cast.gen15 $W/b.blend --fine 0.6 --only top,shoes`, then `morpho.render`.

## 8. The loop: look, name the largest gap, fix it, build again

The drawing beside the render, the same crop, in this order: outline, head against body, hairline, eyes, mouth, colours, clothes, back. **One gap at a time.** Every angle at each round; in clay (`morpho.render --clay`) when a form is in doubt.
Usual gaps and their cure: the cards' "What failed" and `DIAGNOSIS.md`.

## 9. Full build, files, the number

```
cd $AI
$PY -m morpho.parallel gen15 $W/full.blend --shots face,front,quarter,side,back        5 minutes, in the background
$PY -m morpho.export $W/full.blend $W/full.glb                                         1 minute
cd $AN
$PY -m motion.lighten $W/full.glb $W/light.glb --ratio 0.04 --least 3600 --keep head=0.12,eye_l=0.3,eye_r=0.3        2 minutes: 5 million points -> 420 000
cd $AI
$PY -m morpho.deliver $W/light.glb $W/cut.png $W/tripo/raw.obj $W/cmp.jpg --el 9 --title "Drawing: NAME" [--without plinth]        40 s
```
`deliver` prints outline (1 is perfect) and colour distance (0) of the model and of TripoSR, and draws all at the same angles. What the drawing lacks (a base) is held out with `--without`. Good so far: 0.87 to 0.96. **Then open the picture**: the number does not see a face.

## 10. It moves: skill `chibi-animate`

1. `motion/cast/landy.py`: `SKELETON` (joints in file units: x, z, -y over 1000; on the scouts' body copy `cast/scout.py`), `PARTS` (part -> joints, first match wins), `HANDS`, `SPRINGS`, `FACE`, `LOOK`, optional `CUT`, then one function a move and `clips()`.
2. The set: `idle`, four entrances, `combo`, `power_1`, `power_2`, `ultimate`, `hit`, `down`, `victory`. Find **one idea** first and draw all from it (rings and doors; cats, wool and moon; ink, breath and dragons). Two characters never share a power.
   Anything on foot (entrance, run-up, a turn round the stage) is one line, `c.go(t0, t1, (x, z), (x, z), steps, style)`; never keys on `slide` and `foot_*` (`chibi-animate` § 5j2).
3. Each move: sign, blow, recovery; `active`, `hit`, `foe`, `light`, `dark`, `look` (face), `view` when higher than 1.4.
4. Effects: `motion/fx.py`, `powers.py`, `doors.py`, `cats.py`, `dragon.py`, `feline.py` (cats with joints: `Cat(t0, t1).run(..).hop(..).pose(..).go(c, skin("snow"))`), `prowl.py` (the figure itself on four paws). A new kind of effect is a new file there, not code in the cast.

```
cd $AN
$PY -m motion.build landy $W/light.glb $W/landy.glb        10 s; --clips combo for one move
$PY -m motion.check landy $W/light.glb                     every line must end with ok
$PY -m motion.cloth landy $W/landy.glb $W/cloth.png --az 0,180   arms up, out, ahead: `web` under 0.035, and no side of a garment that goes up with a hand (`SEW`, chibi-animate § 5k)
node look/look.cjs bundle                                  again after ANY change of apps/web/src/xr/chibi-*.ts
node look/look.cjs moves $W/landy.glb $W/moves.png         35 s: every move at its blows
node look/look.cjs shot $W/landy.glb $W/z.png --size 1100 --clip 0.1,0.2,0.5 power_1:1.35,1.9        a closer look
```
Write three or four moves, look, correct, go on. Look for: something out of the frame, a prop through the body, hair that leaves the head, a face covered, white burnt patches, an effect seen edge-on.
Weight: under 30 MB for a page. Share meshes between effects (`@once`, same arguments), fewer seeds, `--ratio` lower, `--keep` for the face.

## 10b. The cinema mode: skill `chibi-cinema`

The figure has it at once; what is left to make is its fine detail, from the full model (the file `morpho.export` wrote before `motion.lighten`):
```
cd $AN
$PY -m motion.detail $W/landy.glb $W/full.glb $W/detail.glb                                              30 s, 7 to 9 MB; put it in animated/ beside landy.glb
node look/look.cjs shot $W/landy.glb $W/c.png --size 1500 --cinema 1 --detail $W/detail.glb --clip 0.3,0.2,0.4 idle:0       the face, as in the mode
node look/film.cjs $W/board.jpg $W/landy.glb --rival FOE.glb --play ultimate --frame 480x270 --every 9                         a minute: the camera, picture by picture
```
A move that is badly filmed has bad marks (`startup`, `active`, `events`): correct the move, not the camera. After a change of the meshes, bake again.

## 10c. Its place: skill `chibi-decor`

A figure is delivered with the place it belongs to, drawn after two or three free photographs, never with a void:
```
cd $AN/../chibi-decor                                       write the function `landy` in sets.py, add the name to ALL
$PY bake.py $W/decor landy --quick                          a minute: $W/decor/landy/view.jpg, what is seen behind the figure; look, correct, again
$PY bake.py $W/decor landy                                  4 to 10 minutes: set.glb, 1 to 3 MB; put it in animated/ beside landy.glb
node $AN/look/look.cjs shot $W/landy.glb $W/p.png --size 1100 --cinema 1 --place $W/decor/landy/set.glb idle:0
$PY -m unittest discover -s tests
```

## 11. The wardrobe

Add the figure to `CAST` in `motion/wear.py` (slots, titles in English and French, `hold`, `skin`), then `$PY -m motion.wear landy $W/light.glb $W/wear.glb --ratio 0.3 --least 700` (3 to 4 MB).
Try it: `node look/look.cjs wear out.png --figures DIR --clothes DIR 'landy|idle:0|front|{"hat":"feo","top":"jiro"}' 'feo|combo:0.8|quarter|{"top":"landy","bottom":"landy"}'`: its clothes on the widest and the narrowest, theirs on it.

## 12. Into the repository

1. `references/<gen>/` like `references/gen13-vavahady/`: `README.md` (rights, table of files, both scores, rebuild commands, what is guessed), `brief.json`, `morpho/comparison.jpg`, `morpho/model/`, `triposr/full.glb`, `animated/` (`NAME.glb`, `detail.glb`, `set.glb`, `wear.glb`, `moves.jpg`),
   `src/` (scripts, drawing, `imagined/`, `photos/` with `CREDITS.md`). A third-party picture: neither it, nor a cut-out, nor the drawing column of the comparison. No file over 100 MB.
2. `scripts/chibi/build_gallery.py`: one entry, versions `v1` and `anim`; `python3 scripts/chibi/build_gallery.py`. It is on `/chibi`.
3. `chibi-animate/arena/`: `cast.json` (colours, note, `set`: the French name of its place, a French sentence a move), `thumbs/NAME.jpg` (132 pixels: `look.cjs shot .. --clip 0.38,0.2,0.24 idle:0`), the grid's columns in `index.html`.
   `python3 arena/build.py OUT $ESBUILD`; `node arena/check.cjs OUT PREFIX`; open the pictures. The page is shared: no likeness of a real person in it.
4. Online: figures first, page last, then load it once. The host refuses a page over 256 MB in all: `build.py` packs the figures (gzip, 2.2 times smaller) and the page unpacks them in one go (`unpack`), never by the stream of the browser, which waits a frame for each of its hundreds of pieces. Files of 3D are not served to visitors who only have a public link: tell the owner.

## 13. Tests, memory, commit

```
cd $AN && $PY -m unittest discover -s tests            60 s; register the figure in CAST there: it is then checked like the others
cd $AI/.. && $PY -m unittest discover -s tests         30 s
python3 -m unittest discover -s scripts/chibi          from $R
cd $R/apps/web && npx tsc --noEmit && npx eslint src/xr && npx vitest run src/xr        when the viewer changed
```
Then the card (`python3 ai/memory.py new GEN`, fill, `index`, `check`), an entry in `LOG.md`, the task in `.kiro/specs/19-chibi-pipeline-v2/tasks.md`, `docs/handoff.md`. A lesson that will come back goes to the skill, not only to the card.
**Not done until**: every angle and every move were looked at, the scores are written, what is guessed is said.
