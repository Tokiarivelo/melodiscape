# Every function of the kits

Written by `python3 scripts/blender/tools/kit_index.py` from `scripts/blender/*_kit.py`: change the docstring there, then run it again.
Each class holds all of the one before: Kit, Arch, Town, Sculpt, Hamlet, Legend; Quarter follows Hamlet, `craft_kit` follows Sculpt, `cabin_kit` follows `craft_kit`, `deck_kit` follows it, `beast_kit` follows Legend; `mech_kit`, `bones_kit` and `power_kit` stand apart: they write the insides a song puts together. Names in `_` are for the kit only.

## `real_kit.py`

Realistic modelling kit (headless Blender): shells with real openings, round edges, traced occlusion, one matter per surface.

What makes a model look real, and where each thing is done here:
- **Openings, not decals**: `Kit.skin` cuts rounded windows and doors out of a curved shell and gives them a reveal; `Kit.window`
  puts a rubber joint and a pane of glass *set back* in the hole, so the frame throws its own shadow and the inside shows.
- **Edges that catch the light**: `Kit.box` carries the normals of its faces, so its chamfer shades like a rounded edge for 44
  triangles; every other part is smooth below `SHARP` degrees and crisp above.
- **Hollows that are dark because they are hollow**: `finish` casts rays from every corner (no guess from the height).
- **Matter**: every vertex says what it is made of (`MATTER`), stored in the attribute `_matter`; the app's shader
  (`matter-shading.ts`) gives steel, paint, rubber, glass, cloth, wood or concrete their own reflection and grain.

Metres, Z up, nose toward +X. Colours are the hex you want to see. Parts are islands: nothing is welded, nothing decimated.

Constants: `MATTER`, `SHARP`

- `srgb(h: str)`
- `rrect(cx: float, cy: float, w: float, h: float, r: float=0.08, n: int=5)`: A rounded rectangle, counter-clockwise.
- `grown(loop: np.ndarray, d: float)`: A closed counter-clockwise outline moved outward by `d` (inward when negative).
- `inside(p: np.ndarray, loop: np.ndarray)`
- `smooth_path(points, n: int=6)`: Catmull-Rom through the points.

### `Kit`

- `.__init__()`
- `.ranked(rank: int | None, build)`: Runs `build()`, all it adds drawn as `rank` says: 0 at any distance, 1 up to about 350 m, 2 near only, 3 everywhere but near (a stand-in).
- `.place(build, move=(0, 0, 0), turn: float=0.0, flip_y: bool=False)`: Runs `build()` with everything it adds turned round Z (degrees), moved, or mirrored across y = 0.
- `.add(v, faces, color: str, matter: str, normals=None, vary: float=0.0, room=None, rank: int | None=None)`
- `.box(centre, size, color, matter='paint', bevel: float=0.012, turn=None, vary: float=0.0)`: A block whose chamfer shades as a round edge (44 triangles; `bevel=0`: crisp, 12). `turn`: a Matrix or (axis, degrees).
- `.tube(path, r, color, matter='steel', seg: int=10, caps: bool=True)`: A round bar along a path; `r` a number or one radius a point.
- `.bar(a, b, r, color, matter='steel', seg: int=10)`
- `.lathe(profile, centre, color, matter='steel', axis: str='Y', seg: int=24, inside: bool=False)`: A turned part: `profile` = (along the axis, radius), from one end to the other. `inside`: seen from the hollow (a bowl, a rim).
- `.dome(centre, radii, color, matter='paint', seg: int=14, rings: int=7, normal=(0, 0, 1))`: Half an ellipsoid whose pole looks along `normal`: lamps, bolts, buttons.
- `.plate(outline, thick: float, color, matter='steel', at=None, holes=(), bevel: float=0.0)`: A flat cut plate, drawn in its own plane (u, v), `thick` along w. `at`: 4x4 Matrix placing (u, v, w).
- `.normal_of(surface, p: np.ndarray)`
- `.skin(surface, outline, holes, color, matter='paint', step: float=0.45, lines=(), depth: float=0.0, inward: bool=False, reveal=None, push: float=0.0)`: A sheet laid on `surface(points (n, 2)) -> (n, 3)` with holes; each hole gets a reveal `depth` deep along the surface's own normal (in `reveal` = (colour, matter)). `push` moves the sheet along the normal, `inward` turns its face.
- `.sleeve(surface, loop, d0: float, d1: float, color, matter, out: bool=False)`: The wall of a hole (or, `out`, of a raised rim) between two depths along the normal.
- `.rim(surface, a, b, d: float, color, matter='rubber')`: A flat band between two outlines of equal length (`a` outer), `d` above the surface.
- `.pane(surface, loop, d: float, color, matter='glass', step: float=0.35, both: bool=False)`
- `.window(surface, loop, joint: float=0.035, back: float=0.018, glass: str='#1a2227', rubber: str='#141517', matter: str='glass')`: The rubber joint standing 4 mm proud of the sheet round the hole, and the pane set `back` behind it.
- `.finish(name: str, hollow: float=0.7, reach: float=0.9, rays: int=40, ground: bool=False, lift: float=0.003)`: The object: smooth or crisp by the angle, darkened where rays meet another part closer than `reach` metres. `lift`: how far off its surface a ray starts (more than the thickness of a rubber lip, or the sheet round a window looks dirty).
- `.far_away()`: `_lod` of each vertex: 0 = drawn at any distance, 1 = up to about 350 m, 2 = near only. A part goes by its width (its second longest side): a glazing bar five centimetres wide is less than a pixel at 80 m. Leaves are thinned at random.

## `arch_kit.py`

Architecture kit on top of `real_kit.py`: walls with real openings, windows with frames and rooms behind them, balconies, curtain
walls, lofted towers, roofs with their machines, and planting. Metres, Z up, the street front looks at -Y.

A façade is drawn flat: `on(x, y, turn)` places a sheet whose wall runs along +X from 0 to its length, seen from -Y, the inside
of the house behind it (+Y). Every window gets its own room (`_room`: which room, how high in the storey); the app draws the
inside of it, its curtains and its lamps in the shader (`matter-glsl.ts`), so a hundred flats cost no triangles.

Constants: `BLACK`, `WHITE`, `HOME`, `TOWER`, `BRONZE`, `SPRIG`


### `Arch` (all of `Kit`, and)

- `.__init__(seed: int=1)`
- `.on(x: float, y: float, turn: float, build, z: float=0.0)`
- `.quads(corners, color, matter='paint', room=None, normals=None)`: Quads of four corners each, counter-clockwise seen from outside.
- `.block(x0, x1, y0, y1, z0, z1, color, matter='paint', skip: str='')`: A plain block with crisp edges. `skip`: faces nobody sees, among x X y Y z Z (small letter = the low side).
- `.wall(length, z0, z1, holes, color, matter='stone', deep=0.28, reveal=None, x0=0.0, y=0.0, step=2.4)`: A sheet of wall with rectangular openings `(x0, x1, z0, z1)` and their reveals, `deep` metres to the frame.
- `.window(a, b, c, d, y=0.28, cols=1, rows=1, frame=BLACK, glass=HOME, rooms=1, floor=None, high=3.0, wide=0.055, sill=None, bars=None)`: A window filling the opening (a, b, c, d) of the sheet: frame, bars and panes. `rooms`: rooms behind it; `floor`: the level of their floor; `high`: the height of a storey; `bars`: shares of the height of the cross bars instead of `rows`.
- `.pane_flat(corners, glass, rooms=1, v0=0.0, v1=1.0, margin=0.03, split=1)`: One sheet of glass; every one of its `split` panes leans a hair differently, so its reflections break as in the street.
- `.row(spots, z, w, h, **kw)`: Openings of one size at the given x (their left edges).
- `.balcony(a, b, z, out, rail='glass', slab='#8d8c88', metal=BLACK, y=0.0, high=1.05, thick=0.22, sides=True, soffit=None)`
- `.rail(path, z, kind='glass', metal=BLACK, high=1.05)`: A guard along a path (x, y): sheets of glass, upright bars, a wire mesh or a solid parapet.
- `.garage(a, b, c, d, color, y=0.28, boards=9)`
- `.door(a, b, c, d, color, y=0.28, glazed=0.0)`
- `.roof(x0, x1, y0, y1, z, rim=0.45, thick=0.28, wall='#8b8c8c', top='#77756f', matter='stone', units=2, sun=0)`: A flat roof behind its parapet, with its machines, a stair hood and solar panels.
- `.unit(x, y, z, s=1.4)`: A cooling machine on its feet: louvres on the sides, a fan in its ring.
- `.panel(x, y, z, w=1.05, h=1.7)`
- `.pipe_down(x, y, z0, z1, color='#3a3d40')`
- `.loft(sections, color, matter='paint', room=None, inward=False, close=True)`: A skin through closed loops of equal length, one above the other (each (n, 3), counter-clockwise from above).
- `.cap(loop, color, matter='stone', down=False)`
- `.storeys(loop_at, levels, glass=TOWER, slab='#c9ccce', band=0.9, fins=None, out=0.12, per_room=2, every=1, slab_matter='paint', only=None, frame='#30353a')`: Floors of a tower between `levels`, glazed all round. `loop_at(z, out)` gives the outline (n, 3) at a height, moved out by `out` metres. `band`: height of the edge of the floor slab; `fins`: depth of the upright fins; `only(i, j)`: which panes are glass.
- `.ribbon(path, across, w, thick, color, matter='paint', normal=None)`: A flat band swept along a path: `across` one direction a point (the width), `normal` one a point (where its face looks).
- `.green(greens, p)`: The colour of the leaves at a place: it drifts slowly through the crown from one of the greens to the next.
- `.twig(at, out, up, size, color, kind='broad', crown=None, rank=None, wide=1.0)`: A card with the drawing of a twig: its foot at `at`, growing along `up`, facing `out`. `crown`: the direction its light comes from.
- `.clump(centre, radii, n, size, greens, kind='broad', low=-0.2)`: A mass of leaves: cards spread in an ellipsoid, thicker at the skin, darker inside and below.
- `.shrub(x, y, z, r=0.5, h=0.7, greens=('#4d6b2f', '#3f5c2a', '#5f7c38'), kind='broad', n=None)`
- `.grass(x, y, z, h=0.7, colors=('#8d8a4e', '#7c8446', '#a39a5c'), n=5)`
- `.bed(x0, x1, y0, y1, z=0.0, n=None, edge=True, tall=0.55)`: A planted bed: earth, shrubs, grasses and a few stones.
- `.rock(x, y, z, r, color='#8d8b85')`: A boulder: a ball cut by a few planes, its edges worn, a little rough.
- `.limb(a, b, r0, r1, color, bend=0.12, n=5, seg=7)`: A branch that is never quite straight; returns its points.
- `.tree(x, y, z, high=6.5, spread=1.9, greens=('#55752f', '#476628', '#6b8a3a'), bark='#6d6256', leaves=1300, kind='small', size=0.4, bare=0.34)`: A young street tree: a trunk, limbs that fork twice, and cards of leaves along the thin twigs.
- `.paving(x0, x1, y0, y1, z=0.0, color='#a5a29b', step=1.2, thick=0.1)`

## `town_kit.py`

Masonry on top of `arch_kit.py`: what the streets of an old city are made of. Cornices on brackets, lintels, arches, sash windows,
stoops, shop fronts with their sign and awning, bay windows, fire escapes, water tanks, chimneys, lettering. Metres, Z up.

Everything is drawn on a flat façade like `Arch.wall` (along +X, seen from -Y); `around` puts one façade on each side of a plan.

Constants: `STONE`, `IRON`


### `Town` (all of `Arch`, and)

- `.around(x0, x1, y0, y1, build, sides='fbrl')`: `build(length, side)` on each side of a rectangle: f(ront), r(ight), b(ack), l(eft).
- `.band(length, z, high=0.22, out=0.06, color=STONE, matter='stone', ends=True, x0=0.0)`
- `.cornice(length, z, out=0.5, high=0.7, color=STONE, matter='stone', brackets=0.7, ends=True, x0=0.0, dentils=False)`: A crowning cornice: a frieze, brackets, a corona and its gutter mould.
- `.quoins(length, z0, z1, color=STONE, high=0.42, out=0.035)`
- `.arch(a, b, spring, color, matter='brick', ring=STONE, deep=0.28, rise=None, n=12, wide=0.24, y=0.0, out=0.05)`: Turns the head of a rectangular opening (a, b) into an arch above `spring`: the corners filled in the plane of the wall, the soffit and the ring of voussoirs. Returns the top of the opening the wall must have.
- `.sash(h, y=0.22, frame='#ded8ca', floor=None, high=3.2, lintel=STONE, sill=STONE, cols=1, glass=HOME, hood=False, ac=None)`: A sash window in the opening `h`: the upper half stands ahead of the lower one; stone above and below.
- `.bay(x0, x1, z0, z1, out=0.75, color='#d9d3c6', matter='paint', glass=HOME, cap='#5a5e60', frame='#f0ece2')`: A bay window with canted sides, one storey high; stack them for several.
- `.fire_escape(a, b, levels, out=1.05, color=IRON)`: Iron landings at the levels with a stair from each to the next and a ladder hung over the street.
- `.tank(x, y, z, r=1.45, high=3.0, legs=2.6)`: A cedar water tank on its steel trestle.
- `.chimney(x, y, z, high=1.8, w=0.9, d=0.6, color='#7d4433', pots=2)`
- `.bulkhead(x, y, z, w=2.6, d=3.4, high=2.6, color='#8d5a45', matter='brick')`: The head of the stairs on a roof, with its door.
- `.vents(x0, x1, y0, y1, z, n=6)`
- `.stoop(a, b, z, out=2.4, color='#8a6a56', iron=IRON)`: Steps up to a door between two stone cheeks, with an iron handrail.
- `.awning(a, b, z, out=1.1, drop=0.55, colors=('#7c2f2a', '#e9e2d2'), stripe=0.32, valance=0.22)`
- `.shop(a, b, z1, color='#27433a', sign=None, text='#efe6cf', door='r', y=0.35, glass='#1a1f21', riser=0.5, lamps=True, awn=None, high=3.8)`: A shop front filling the opening (a, b, 0, z1): a panelled riser, a wide pane with transoms, a door set back, a sign board.
- `.text(words, x, y, z, high, color, matter='paint', deep=0.03, down=False, gap=1.25)`: Raised letters centred at (x, z) on the plane y (`down`: one under another).
- `.flat_roof(x0, x1, y0, y1, z, rim=0.9, wall='#8a5340', matter='brick', coping=STONE, top='#6b6a67', units=1)`
- `.piers(length, levels, bay=3.0, pier=0.9, deep=0.35, wall=STONE, spandrel='#6d6a62', glass=HOME, lights=2, frame='#2f3234', head=0.62, matter='stone', between='stone', rib=0.0, mull=0.0, corner=None, x0=0.0)`: A façade of upright piers with windows and dark spandrels set back between them, floor over floor: the skin of the towers of the twenties. `head`: share of a storey that is glass; `rib`: a thin rib proud of each pier; `corner`: width of the corner piers.
- `.car(color, glass='#15191c')`: A parked car, nose to +X, 4.2 m long: only an extra seen through a car park (the cars of the streets are `build_cars.py`).
- `.deck(x0, x1, y0, y1, z, color='#6f6d69')`
- `.mast(x, y, z, high, r=0.35, color='#b9bec2', light=True)`

## `sculpt_kit.py`

Sculpted shells and bodies (headless Blender): a shape written as a signed distance, meshed, then really cut.

`Kit.skin` lays a sheet on one surface; a car, an aeroplane or an animal has no single surface. Here:
- `Sculpt.solid(field, lo, hi, step)` meshes a field `P (n, 3) -> distance (n,)` (negative inside), puts every vertex exactly on it and
  removes the triangles the flat places do not need. The light still follows the field: a face of twenty centimetres shades as a curve.
- `outline(points)` turns a drawing seen from the side, the front or above into a field; `smax` crosses three of them (that is how a car
  body is drawn: side view, plan, section), `smin` joins volumes with a fillet (that is how an animal is made).
- `Sculpt.front/back/side/top(solid)` are surfaces for `Kit.skin`, `Kit.window`, `Kit.rim`: the drawing is thrown on the solid.
- `slab(surface, loop, up, down)` is a cutter that follows the surface: windows, lamp pockets, 5 mm gaps between panels.
- `Solid.cut(cutters)` / `Solid.piece(cutter)` are booleans; `Sculpt.put` paints the outside one matter, what the knife opened another.

Metres, Z up, nose toward +X, like the other kits.

- `smin(a, b, k)`: Union with a fillet `k` wide.
- `smax(a, b, k)`
- `ease(t)`
- `ell(P, c, r)`
- `cone(P, a, b, ra, rb)`
- `chain(P, pts, n: int=5)`: A limb through (x, y, z, r) points, smoothed: no beads.
- `slab_box(P, lo, hi, r=0.0)`
- `outline(points, smooth: int=0, cell: float=0.012, margin: float=0.6)`: The field of a closed drawing (n, 2): negative inside. `smooth` > 0: a spline through the points.
- `evaluate(field, P, n: int=400000)`
- `gradient(field, P, h: float=0.002)`
- `prism(loop, axis: str, a: float, b: float)`: A closed drawing pushed along an axis: "y" (drawn in x, z), "x" (drawn in y, z), "z" (drawn in x, y).
- `drum(centre, r: float, half: float, axis: str='y', seg: int=72)`: A cylinder cutter: a wheel arch, a port hole.
- `ribbon_loop(path, w: float)`: The closed drawing of a line `w` wide.
- `resample(loop, step: float, closed: bool=True)`

### `Solid`

- `.__init__(v, f, field)`
- `.cut(*cutters)`
- `.piece(cutter)`
- `.split(cutter)`: (what the cutter holds, the rest)

### `Sculpt` (all of `Town`, and)

- `.solid(field, lo, hi, step: float=0.02, keep: float=1.0, loose=None)`: The field as a closed mesh; `keep`: share of the triangles left by the clean-up of the flat places; `loose(P)`: how freely each vertex may go, 0..1 (the hidden side of a shell first).
- `.put(s: Solid, color, matter='paint', cut=('#141517', 'rubber'), tol: float=0.0015, rank=None, tint=None, vary: float=0.0)`: The solid in the model: its own surface in `color`, what the knife opened in `cut`. `tint(P, N) -> (n, 3)` linear colours.
- `.stand_in(field, lo, hi, step: float=0.06, keep: float=0.4, reach: float=0.12)`: What is drawn from afar in place of all that is in the model so far: the plain closed volume of `field`, each of its faces in the colour and the matter of the part next to it (panes turn to dark paint). Call it last, before `finish`.
- `.thrown(field, way, start: float, end: float, steps: int=72)`: Surface for the kit: "side" (x, z) on the -Y side, "front" (y, z) at +X, "back" (-y, z) at -X, "top" (x, y), "belly" (x, -y). `way` can also be a function (points (n, 2), distances) -> places, for a sheet that leans. The first place met from `start` towards `end`: a search that ends too soon leaves its points hanging in the air.
- `.normal_of(surface, p)`: Of a solid: from its field; of any other surface: from its two directions.
- `.slab(surface, loop, up: float=0.03, down: float=0.05, step: float=0.06, holes=())`: A cutter that follows the surface: from `up` above it to `down` under it.
- `.gap(surface, path, w: float=0.006, down: float=0.014, step: float=0.05, closed: bool=False)`: The cutter of a gap between two panels, along a line drawn on the surface.
- `.on_surface(surface, path, off: float=0.0, step: float=0.05)`

## `hamlet_kit.py`

Old country building on top of `sculpt_kit.py`: roofs laid tile by tile, thatch, hand-hewn timber frames, leaded casements, plank
doors, dressed corner stones, climbing roses, cottage gardens. Metres, Z up, the front looks at -Y; walls are drawn flat with `on`.

What makes an old house look real, and where it is done: every tile lies a little differently and is of another firing (`tiles`), the
ridge sags (`sag`), a beam is never straight (`beam`), stones at the corners break joint (`quoin`), and green grows at the foot.

Constants: `TAU`, `OAK`, `PLASTER`, `IRON`, `CLAY`, `SLATE`, `STONESLATE`, `SHAKE`, `MOSS`

- `noise(x, seed=0.0)`: Smooth, cheap, in -1..1 (one number a point).

### `Hamlet` (all of `Sculpt`, and)

- `.tiles(eave, along, up, wide, high, pal=CLAY, gauge=0.115, w=0.17, thick=0.014, moss=0.06, sag=0.0, side=None, wobble=1.0)`: Rows of tiles on a slope: `eave` its lower left corner, `along` and `up` unit vectors, `wide` x `high` metres. `side(v)`: the (left, right) ends of a row `v` metres up, for hips and valleys. `sag`: how deep the ridge has sunk in the middle.
- `.deck(q, pal=CLAY, thick=0.05)`: The boards under a slope `q` (four corners, counter-clockwise from above); from afar they stand for its tiles.
- `.ridge(a, b, r=0.11, color='#7d4430', step=0.42, sag=0.0)`: Half-round tiles astride a ridge or a hip, each lapping the next, bedded in mortar.
- `.gable_roof(x0, x1, y0, y1, eave, ridge, over=0.42, verge=0.3, pal=CLAY, cap='#7d4430', sag=0.05, moss=0.06, board='#4a3a2c', gutter=True, barge=True, **kw)`: Two slopes over the plan (ridge along X): laid tiles, boarded underside, rafter feet, barge boards, ridge tiles, gutters.
- `.thatch(x0, x1, y0, y1, eave, ridge, over=0.55, hip=1.1, thick=0.34, color='#8b744a', brows=(), n=(260, 150))`: A combed thatch: one soft skin over the whole house, hipped at the ends, lifted over the windows (`brows`: x, side, half width, height), cut square at the eaves, a scalloped ridge held by hazel rods.
- `.beam(p, q, w=0.2, out=0.045, color=OAK, n=7, peg=True)`: A hewn oak in the plane of the wall, from p to q (x, z), standing `out` proud, never quite straight.
- `.frame_wall(length, z0, z1, posts, rails=(), braces=(), holes=(), plaster=PLASTER, w=0.2, deep=0.16, oak=OAK)`: Plaster between oaks. `posts`: x of the uprights, `rails`: heights, `braces`: ((x, z), (x, z)); nothing crosses a hole.
- `.gable(width, z0, z1, holes=(), color=PLASTER, matter='stone', oak=None, deep=0.16, struts=4)`: The triangle of wall under a roof, `width` at `z0` and its peak at `z1`, with its frame when `oak` is a colour.
- `.quoin(length, z0, z1, color='#b3a888', big=0.52, small=0.3, high=0.28, out=0.03)`: Dressed stones at both ends of a wall, long and short in turn.
- `.casement(h, y=0.1, frame='#e6e0d0', lead=(2, 3), leaves=2, glass='#15181a', floor=None, high=2.6, sill=None, shutters=None, flowers=False)`: A small-paned window of `leaves` casements, `lead` panes across and up in each; shutters and a box of flowers if wanted.
- `.window_box(a, b, z, y=0.0, colors=('#c9283a', '#e0566a', '#f3ece4', '#d98fb4', '#8d5bb5'))`
- `.planks(a, b, c, d, color='#5d4632', y=0.12, arch=0.0, frame=OAK, light=True)`: A plank door with long iron hinges, studs, a ring and a small leaded light.
- `.lantern(x, y, z, s=1.0)`: A wall lantern on its bracket, seen from -Y.
- `.climber(path, spread=0.45, greens=('#4c6c30', '#5d7f3b', '#3f5b2a'), blooms=None, n=130, y=-0.1)`: A rose or ivy on a wall: a woody stem along `path` (x, z) and a coat of leaves, flowers if `blooms` names colours.
- `.border(x0, x1, y0, y1, n=None, colors=('#b9456b', '#e8d9ee', '#7b5bb0', '#f0c34a', '#d8434f', '#f4efe6'))`: A cottage border: low leaves, grasses, tall spires of hollyhock and lupin at the back.
- `.barrel(x, y, z=0.0, h=0.85, r=0.3, lying=None)`: An oak cask with iron hoops, on end or lying along an angle.
- `.flags(path, w=1.1, seed=0)`: Stepping stones along a path (x, y).
- `.stack(x, y, z0, z1, w=0.95, d=0.62, color='#84472f', matter='brick', pots=2, foot=None, clay='#a65f42')`: A chimney stack with a corbelled head and clay pots; `foot`: (width, top of the slopes) of a wider breast below.
- `.done(name, reach=1.3, hollow=0.66)`

## `legend_kit.py`

Towers, spires and mounds on top of `hamlet_kit.py`, for castles, manors and everything out of a tale. Metres, Z up, front at -Y.

- `spun_tiles`: tiles laid in rings on any turned roof (cone, bell, witch's hat); `hip_roof`: a roof of four slopes through any levels
  (pyramid, mansard, bell-cast), tile by tile; `cresting`: the iron lace on a flat roof.
- `round_tower`: battered base, string courses, corbelled gallery with battlements, windows, roof, finial, flag.
- `mound`: a hill whose steep parts are bare rock. `bend`: leans or curls what stands above a height (the crooked tower of a wizard).

Constants: `TAU`

- `off_plumb(k, a, b, w, t, up, color, matter='wood', amount=0.03)`: A board nailed by someone in a hurry.

### `Legend` (all of `Hamlet`, and)

- `.twins(build)`: `build()` twice from the same dice: in full for the visitor beside it, plain (`self.coarse`) for the middle distance and beyond.
- `.spun_tiles(profile, centre=(0, 0, 0), pal=SLATE, gauge=0.2, w=0.24, thick=0.018, moss=0.05, wobble=1.0, base=True, seg=40)`: Tiles in rings on the surface turned from `profile` ((radius, height) from the eave up).
- `.laid_stones(profile, centre=(0, 0, 0), color='#8c8375', gauge=0.42, w=0.62, out=0.05, seg=48)`: Walling of real stones on a turned wall (`profile`: (radius, height)): each a cushion of its own size, the mortar set back.
- `.hip_roof(x0, x1, y0, y1, levels, pal=SLATE, gauge=0.2, w=0.24, thick=0.016, moss=0.05, hip='#5a5e63', flat=True, sag=0.0)`: Four slopes through `levels` ((inset, height) from the eaves up): one step is a pyramid or a hipped roof, two a bell-cast or a mansard.
- `.cresting(x0, x1, y0, y1, z, high=0.8, color='#1c1e20', step=0.34, miss=0.0)`: Iron lace round a flat roof: rails, spears, rings; `miss`: share of the pieces that time took away.
- `.finial(x, y, z, s=1.0, color='#b8923c', flag=None, bend=0.0)`
- `.clapboards(L, z0, z1, holes, color, gauge=0.13, bare=0.1, gone=0.0, side=None)`: Weatherboards nailed on the wall y = 0 round its openings, each lapping the one below; `bare`: share that lost its paint, `gone`: share that fell off (tarred felt behind). `side(z)`: the (left, right) ends of a row, for a gable. From afar one flat sheet stands for them.
- `.dress(start: int, color, stone_=('stone',))`: The flat walls of `color` added since the part number `start` become blocks in courses (matter `ashlar`, its place in metres).
- `.drum(profile, centre, color, seg=48)`: A turned wall ((height, radius) upward) of dressed stone whose blocks run round it.
- `.facing(cx, cy, r, deg, build)`: `build` drawn on a wall that is `r` from an axis and looks along `deg` (degrees, -90 = the front).
- `.round_tower(cx, cy, r, z0, z1, roof, wall='#cfc6b2', trim='#ddd5c2', pal=SLATE, gallery=0.55, batter=0.35, windows=(), courses=(), flag=None, matter='stone', gauge=0.62, w=0.6, slit=None, merlons=True, gold='#b8923c', corbel=None)`: A tower from `z0` to `z1` and its cone `roof` metres high; `gallery`: how far its head stands out on corbels (0: none); `corbel`: (height) of the drop under a turret that hangs on a wall.
- `.light(x, z, w, h, trim='#ddd5c2', frame='#4a3b2e', lit=True, y=-0.02)`: A round-headed window set on a wall that stays whole: a stone surround standing out, a room behind its panes.
- `.battlement(L, z, wall='#cfc6b2', trim='#ddd5c2', deep=0.45, corbels=True, matter='stone', step=1.5)`: The head of a curtain wall drawn on y = 0: corbels, a parapet standing out, merlons with their copes and slits.
- `.mound(r, high, flat, seed=1.0, rough=1.0, grass='#6b7a3f', rock='#8a8478', na=200, nr=56, shape=None)`: A hill `r` wide at its foot, level inside `flat` (metres, or a function of the angle) at `high`: grass where it is gentle, rock where it is steep.
- `.tufts(n, spot, h=0.5)`: Grass where `spot()` says (x, y, z).
- `.bend(start: int, move)`: Moves everything added since the part number `start`: `move(v) -> v`. (Normals given by hand are kept.)
- `.star(at, r, color='#d9b84e', thick=0.02, points=5, turn=0.0, matter='steel')`

## `quarter_kit.py`

What the buildings of a real town share (bpy 5): façades of punched windows, car parks, signs on masts, shop shelves behind panes,
sheds, saw-tooth and mansard roofs, air conditioners, bicycles' racks, flags. Used by `build_shops.py`, `build_civic.py`, `build_homes.py`.

Metres, Z up, the front looks at -Y. Inside `on` / `around` / `rows`, x runs along the wall, y goes into the building, z up.

Constants: `TARMAC`, `KERB`, `LINE`, `CARS`, `GREENS`

- `louvres(k, a, b, c, d, y=0.05, color='#8f9498', n=None)`: A louvred panel in the opening (a, b, c, d).

### `Quarter` (all of `Hamlet`, and)

- `.rows(length, z0, floors, s, bays, w, h, color, matter='stone', sill=0.9, deep=0.2, win=None, top=0.0, skip=None, edge=0.0)`: A wall with `floors` x `bays` windows; `win(q, i, j)` draws each (default: a sash); `skip(i, j)`: no window there.
- `.lap(length, z0, z1, holes, color, gauge=0.17, gable=0.0)`: Painted weatherboards, each lapping the one below, round the openings of the wall y = 0; `gable`: the top is a triangle that high.
- `.window_box(a, b, z, y=0.0, colors=('#c9283a', '#e0566a', '#f3ece4', '#d98fb4', '#8d5bb5'))`: A box of geraniums with a fifth of the leaves of `Hamlet.window_box`: a street has a hundred of them.
- `.yard(x0, x1, y0, y1, color=TARMAC, kerb=True)`: A tarmac yard with its kerb, a hand above the ground.
- `.bays(x0, y, n, turn=90, wide=2.5, long=4.9, cars=0.6, seed=0, line=LINE)`: `n` parking bays side by side along +X from `x0`, their middle at `y`; `cars`: share of them taken.
- `.car(color, glass='#15191c')`: A parked car, nose to +X, 4.3 m long: rounded body, cabin of glass, wheels in their arches, lamps and plates.
- `.mast_sign(x, y, high, w, h, build, post='#d9d8d4', posts=1, r=0.13)`: A sign seen from both sides on a mast: `build()` draws one face, local x 0..w, z 0..h, on the plane y = 0.
- `.disc(x, y, z, r, color, matter='paint', thick=0.04, seg=28)`: A flat disc looking at -Y.
- `.shelves(x0, x1, y, z=0.05, high=1.7, n=4, colors=('#c8452f', '#d99a2b', '#6f9a35', '#3f7fb0', '#e8e2d2', '#8a3f7a', '#e07a30'))`: Shop shelves full of goods, looking at -Y: what a pane shows by day.
- `.glazed(length, z0, z1, bay=1.7, frame='#33373a', glass='#1a1f21', y=0.12, rooms=2, x0=0.0, mid=None)`: A wall all of glass in slim posts, `mid`: heights of cross bars.
- `.slide_door(a, b, z=2.4, y=0.08, frame='#3a3f43')`: Two sliding leaves of glass with their track box.
- `.mansard(x0, x1, y0, y1, z, high=3.0, back=1.25, color='#5d666c', matter='steel', dormers=4, side=2, stone='#d8ccb2', frame='#e8e4da', deck='#6d7276')`: The zinc attic of a Paris building: a steep slope all round with dormers in stone, a flat zinc top with its ridge and chimneys.
- `.slopes(x0, x1, y0, y1, eave, ridge, over=0.45, verge=0.3, color='#7d4434', matter='tile', cap=None, board='#4a3a2c', gutter='#4d5052', hip=0.0)`: A two-sided roof, ridge along X, its tiles drawn by the matter (`Hamlet.gable_roof` lays every tile: a hundred thousand triangles, for a cottage seen from its garden only). `hip`: metres the ends lean in.
- `.gable_end(x, y0, y1, z, ridge, color, matter='brick', face=1)`: The triangle of wall under a ridge along X; `face` 1 looks to +X, -1 to -X.
- `.sawtooth(x0, x1, y0, y1, z, teeth=4, high=2.4, roof='#7d6f64', wall='#8d5a46', frame='#4a5358')`: A north-light factory roof: `teeth` along X, the glazed faces look at -X.
- `.flag(x, y, high, colors, w=1.8, h=1.2)`: A flag of upright bands on a white pole, in a light wind.
- `.bin(x, y, z=0.05, color='#3f6b4f', s=1.0)`
- `.ac(x, y, z, turn=0)`: The outdoor half of an air conditioner.
- `.hedge(x0, x1, y0, y1, high=1.0, n=None)`
- `.lawn(x0, x1, y0, y1, color='#5b7434')`
- `.end(name, reach=1.6, hollow=0.6)`

## `craft_kit.py`

What boats and aircraft share (bpy 5): skins through rows of points, hulls with their bands of paint, deckhouses with real windows, rails,
masts and rigging, wings, engines, letters on any curve. On top of `sculpt_kit.py`; used by `build_boats.py` and `build_aircraft.py`.

Metres, Z up, bow or nose toward +X, port (left) at +Y. A boat floats at z = 0: what is under is under water, at most `UNDER` metres of it
(the app sinks the model by that much).

Constants: `UNDER`, `ROPE`, `TEAK`, `OAR`

- `rect(a, b, c, d)`
- `split_long(v, f, limit: float)`: The same flat drawing with no edge longer than `limit`: long edges are halved, on both sides alike.

### `Craft` (all of `Sculpt`, and)

- `.rows(rows, color, matter='paint', closed=True, inward=False, rank=None)`: A skin through rows of points of equal length, its face away from the middle of the rows (whichever way they were drawn).
- `.lid(loop, color, matter='paint', towards=(0, 0, 1), rank=None)`: A flat (or nearly flat) closed outline filled, its face `towards` a direction.
- `.hull(c: dict)`: The outside of a boat, both sides. `c`: L length, B beam, `beam(t)` share of the half beam at the deck (t: 0 stern, 1 bow), `sheer(t)` height of the deck edge, `keel(t)` lowest point (cut at -UNDER), `full(t)` 0.2 a barge .. 1 a V, `rake` metres the bow leans out, `bands` = [(top, colour, matter)...] upward: a height, or a string "-0.3" = under the sheer; the last one None = the sheer.
- `.flank(p)`: The surface of the starboard side for letters and ports: p = (x, z) with x counted along the boat.
- `.deck_line(drop=0.0, inset=0.0, t0=0.0, t1=1.0, n=40)`: The deck edge of the starboard side from stern to bow, `drop` under the sheer and `inset` inside it.
- `.deck(drop, color, matter='wood', inside='#eceae2', inset=0.06, rail=('#8a5f36', 'wood', 0.045))`: A deck `drop` under the sheer, the bulwark's inner face, and the capping rail.
- `.house(plan, z0, z1, color, holes=(), lean=0.0, roof=None, over=0.12, matter='paint', glass='#18222a', top_matter='paint', joint=0.045, thick=0.08)`: Walls round `plan` (x, y corners counter-clockwise, rounded beforehand) from z0 to z1, leaning in by `lean`, with real windows. `holes`: (side, a, b, low, high): on the wall between two corners of the plan ("f" the front at +X, "s" both sides, "b" the back), a..b metres along it from its middle (+ = toward the bow, or to port), low..high above z0.
- `.round_loop(loop, r, n=4)`
- `.plan(x0, x1, w, bow=0.6, r=0.25)`: The outline of a deckhouse, x0 its back, x1 its front, `w` wide, its front rounded by `bow`.
- `.rails(path, high=1.0, color='#e8eaea', bars=3, step=1.4, r=0.018, matter='paint')`: Stanchions and rails along a path on a deck.
- `.line(a, b, sag=0.0, r=0.012, color=ROPE, matter='cloth', n=10)`: A rope or a wire that hangs by `sag`.
- `.fender(p, r=0.13, high=0.55, color='#f2f2ee')`
- `.ring_buoy(p, way='Y', r=0.36)`
- `.flag(p, colours, w=0.9, h=0.6, way=-1)`: Three stripes in the wind, trailing toward -X (`way`).
- `.decal(surf, words, u, z, high, color, matter='paint', off=0.006, flip=False, step=0.0)`: Letters laid on a surface; `flip`: on the other side of the vehicle (y mirrored), still readable. Their triangles are split down to `step` metres (default a fifth of a letter): a long one would dive into a round body.
- `.airfoil(chord, thick, n=14, camber=0.02)`: The section of a wing: (behind the leading edge, up), nose first, over the top and back below.
- `.wing(sections, color, matter='paint', tip=None, upright=False, inside=False)`: A skin through `sections` = [(x of the leading edge, y, z, chord, thickness)...]; `upright`: a fin (its thickness lies along Y).
- `.done(name, far=None, hollow=0.7, reach=1.2, rays=28, ground=False)`: `far()`: what is drawn from afar in place of everything; without it the parts go by their size.

## `cabin_kit.py`

What one sees and touches inside a vehicle (bpy 5): dials with their figures, screens, switches, vents, levers, wheels, seats in fluted leather with their
piping, stitches, trimmed panels, straps, wicker. On top of `craft_kit.py`; used by `build_cabins.py` for the views from inside.

Everything on a panel is drawn in the frame of that panel: `k.on(place, towards)` then x to the right **as the traveller sees it**, y up, z towards the eye.

Constants: `INK`, `IVORY`, `RED`, `UPRIGHT`, `SHOWS`, `FULL`


### `Cabin` (all of `Craft`, and)

- `.life()`
- `.sitter(who, x, y, z, turn=0.0, look=0.0)`: Someone of `build_people.py` on the cushion whose top has its middle at (x, y, z), turned to the left by `turn` degrees; `look`: where the head rests, degrees to the left.
- `.horizon(x, y, w, h, round_=False, z=0.0028)`: The artificial horizon: sky and ground lean in the app.
- `.on(place, towards=(-1, 0, 0), up=(0, 0, 1), turn: float=0.0)`: The frame of a panel: origin at `place`, z along `towards` (to the eye), y as near `up` as it can be, turned by `turn` degrees.
- `.words(text, x, y, high, color=IVORY, matter='plain', z=0.001, turn=0.0)`: Flat letters centred at (x, y) of the panel.
- `.flat(loop, color, matter='plain', z=0.0)`: A flat shape on the panel.
- `.dial(x, y, r, figures=(), title='', start=-128.0, end=128.0, ticks=40, face=INK, ink=IVORY, ring=SILVER, hand=0.3, red=None, deep=0.012, hub=True, lit=True)`: A round instrument: bezel, sunk face, ticks (a long one at each figure), figures, name. The app draws the needle: by the name of the dial (`SHOWS`), or trembling at the share `hand` of its way. An altimeter goes round once in a hundred (figures 0 to 9), a compass is a full circle (N E S O).
- `.lcd(x, y, w, h, what='map', frame='#0b0c0e', seed=3)`: A lit display in its black frame: "map" streets and a blue way, "horizon" the artificial horizon, "list" lines of text, "bars" levels, "stops" a line and its stations.
- `.button(x, y, w=0.018, h=0.012, color='#1d1f23', mark=None, z=0.0)`
- `.lamp(x, y, r=0.006, color='#38d46a', z=0.0)`
- `.knob(x, y, r=0.014, high=0.016, color='#1b1c1f', cap=SILVER, z=0.0)`: A knurled knob with its bright cap and its mark.
- `.toggle(x, y, up=True, z=0.0)`: A bat switch in its nut.
- `.vent(x, y, w=0.14, h=0.07, round_=False)`: An outlet of air: its frame, slats that lean, a wheel in the middle.
- `.grill(x, y, r=0.07, color='#a9adb2')`: A loudspeaker under its pierced plate.
- `.quadrant(x, y, levers, high=0.1)`: Levers in their slots: `levers` = [(colour of the knob, share of the way)...].
- `.stitch(path, color='#e9d8b6', long=0.007, gap=0.004, r=0.0009)`: A seam: small threads one after the other along a path that lies on the leather.
- `.pad(lo, hi, color, matter='leather', r=0.03, step=0.014, keep=0.5, tufts=None, wave=0.004)`: A stuffed block. `tufts` = (axis along which the flutes follow each other, pitch): seams pressed in between two flutes.
- `.armchair(x, y, z, w=0.52, color='#8b4a26', piping='#e9d8b6', lean=17.0, head=True, belt=True, high=0.66, matter='leather', flutes=0.062, step=0.012, shell=None, keep=0.35)`: A seat worth a photograph: fluted cushion and back, fat bolsters, piping, head rest on its rods, belt and buckle. (x, y, z): middle of the cushion's top; faces +X.
- `.webbing(path, w=0.046, color='#1a1b1e')`: A flat strap along a path.
- `.gaiter(x, y, z, r=0.055, high=0.09, color='#1f2023')`: The leather boot of a lever, in folds.
- `.steering(r=0.19, rim='#4a2413', matter='wood', spokes=3, drop=0.0, hub='M')`: A wheel in its own frame: centre at the origin, its face along +z (to the driver), y up. Rim, pierced spokes of polished steel, boss, rivets.
- `.strap(p, color='#e9e6de', drop=0.24)`: A strap for a standing traveller: the loop of webbing and its ring, under the bar at `p`.
- `.wicker(loop, z0, z1, r=0.011, stakes=0.055, colors=('#b07d45', '#a06f3a', '#bd8c52', '#94632f'), inward=False)`: A wall of woven willow round `loop` (closed, x y): strands over and under the stakes, no two rows in step.

## `deck_kit.py`

Where one flies from, inside the aircraft of the towns (bpy 5): the flight deck of an aeroplane, the bridge of an airship, what stands behind them.
On top of `cabin_kit.py`; used by `build_aircraft.py` and `build_flyers.py`. One file serves the town and the seat (`xr/views/ride-cabins.ts`).

Metres, Z up, nose toward +X. (x, z) is always the middle of the top of a pilot's cushion: the eye is 0.72 above it.

Constants: `TAU`, `BRASS`, `WALNUT`, `SILVER`, `BLACK`


### `Deck` (all of `Craft`, and)

- `.flight_deck(x, z, floor, y=0.42, wide=0.54, field=None, screens=False, engines=2, leather='#5a3a26', piping='#d9c7a4', board='#2b2e31', name='', roof=None, shelf=1.5)`: Two pilots side by side: chairs, board of instruments (`screens` or the dials of old), yokes, pedals, the pedestal with a lever for each of the `engines`. `field`: the body, which cuts the board to its shape; `wide`: half the board; `roof`: height of a panel of switches overhead; `shelf`: how far ahead of the cushion the dark cover over the board runs, to the foot of the windscreen.
- `.bridge(x, z, floor, y=0.44, half=0.46, field=None, leather='#6e3c1c', piping='#e9d8b6', wood=WALNUT, levers=3, seed=12)`: The front of an airship's car: two armchairs, a wheel each as in the great airships, a desk of dark wood with its dials and two lit maps.
- `.chart_table(x, y, floor, long=1.5, deep=0.75, wood=WALNUT, seed=7)`: A table with a chart held by its weights, a lamp on an arm, rolls of maps under it.

## `people_kit.py`

People aboard the aircraft (bpy 5): whole bodies at real size sitting in the seats of `cabin_kit.armchair`, own designs, nobody's face.
`build_people.py` makes a file of each (seen from the seat beside), `Deck.sitter` puts a light copy in the model (seen from the town).

Metres, Z up, facing +X. The origin is the middle of the top of the cushion, as (x, y, z) of `armchair`. A body is a line of bones: the back leans with the
chair, a hand or a foot is put where it belongs (yoke, wheel, knee, pedal, floor) and elbow and knee follow (`bend`).

Constants: `THIGH`, `SHIN`, `UPPER`, `FORE`, `HIP`, `NAVY`, `WHITE`, `GOLD`, `INK`

- `bend(a, b, l1, l2, hint)`: The joint between a and b of two bones, on the side of `hint`. Too far: the bones stretch as far as they go.
- `frame(way, up)`: Columns: `way`, across, `up` as near as it can be.
- `folds(P, d, deep, way=(3.0, 1.0, 26.0))`
- `person(k, c: dict, fine: float=1.0)`: `c`: what they wear and do (`build_people.py`, `PEOPLE`). `fine`: 1 to be looked at from half a metre, 3 for a window seen from the town.

## `beast_kit.py`

Living bodies (headless Blender): what an elephant, a whale and a reef have in common, on top of `sculpt_kit` and of the `Fay` kit.

- `cells(P, k, seed)`: distances to the two nearest seeds of a Voronoi pattern and the number of the nearest one. Patches of a giraffe, scutes of a
  turtle, billows of a cloud, pores of a coral all come from it: they close all round a body, without a seam.
- `Beast.body(field, lo, hi, step, tone)`: a body meshed twice, fine beside the visitor (rank 2), plain for the distance (rank 3): the light
  version has the same field, so the same outline and the same swim.
- `Beast.eye` (a wet ball between two lids; `eye_on` sets it in the skin), `Beast.ear`, `Beast.locks` (hair in tapered strands), `Beast.fin` (a thin sheet with rays).

Metres, Z up, nose toward +X: the vertex shader bends swimmers along x (`SWIM_BODY` in polished-materials.ts).

Constants: `TAU`, `UP`

- `cells(P, k: float, seed: float=0.0, stretch=(1, 1, 1), loose: float=0.9)`: (nearest, second nearest) distance in cells one metre / `k` wide, and a number 0..1 that belongs to the nearest seed.
- `fbm(P, k: float, seed: float=0.0, octaves: int=3)`: Soft uneven noise in space, about -1..1, `k` waves a metre for the largest.
- `barrel(P, stations, round_: float=2.0)`: A trunk along x through (x, back, belly, half width) sections: the height of its back, of its belly, how wide it is between.
- `within(P, lo, hi, field, margin: float=0.3)`: `field(points)` only where it matters: inside the box and `margin` round it. Farther points get their distance to the box, which is all a union needs.
- `limb_at(P, pts, n: int=9, flat: float=1.0, margin: float=0.3)`: The distance of `limb` alone, worked out near the limb only.
- `limb(P, pts, n: int=9, flat: float=1.0)`: `chain` that also says how far along the limb each point is (metres from its root); `flat` < 1 thins it across y.
- `folded(P)`: The same point on the left side: a body drawn once for both.
- `turned(P, at, x=0.0, y=0.0, z=0.0)`: Points in the frame of a part that stands at `at`, turned by these degrees.
- `paint(*pairs)`: `paint(base, (colour, share), ...)`: colours laid one on the other, each by its share 0..1 (n,).

### `Beast` (all of `Fay`, and)

- `.body(field, lo, hi, step, tone, matter='skin', far: float=4.0, keep: float=1.0, plain=None, far_keep: float=0.6, head=None)`: `field` in full (rank 2), and `far` times coarser for the middle distance and beyond (rank 3); `plain`: a simpler field for the far one. `head`: (axis, place, step): beyond that place along the axis the mesh is finer (a face needs half the step of a flank).
- `.eye_on(field, inside, way, r: float, *args, sunk: float=0.45, **more)`: `eye` set in the skin of `field`, seen from a point inside the head.
- `.eye(at, way, r: float, iris=('#8a5a24', '#3a2210'), pupil=0.5, slit=1.0, white='#1a120c', lid='#4a4038', lids: float=1.0, up=UP, sharp: float=0.72, matter='paint')`: A wet ball looking along `way`; `pupil`: its share of the iris, `slit` < 1 narrows it across, > 1 flattens it; `sharp`: where the iris ends.
- `.ear(at, way, out, long, wide, color, inside, cup: float=0.35, tip: float=0.5, thick: float=0.012, edge=None, matter='fur', fold: float=0.5)`: A cupped ear: rises along `way`, its hollow looks along `out`; `tip` 0 pointed .. 1 round; `fold`: how much its foot is rolled.
- `.locks(roots, ways, long, wide, colors, droop: float=0.4, curl: float=0.15, rows: int=5, matter='fur', keep: float=0.14, flat: float=0.35, out=None)`: Hair in tapered strands: one at each root, along its way, falling by its weight. `out`: normals of the skin (light falls on them as on it). A share `keep` of them, wider, is drawn from afar.
- `.sheet(V, color, thick, matter='skin', rank=None)`: A thin leaf through `V` (rows, points, 3) with two faces and a rim; `thick`: a number or (rows, points).
- `.fin(root, tip, color, thick: float, rays: int=0, wave: float=0.0, rows: int=14, cols: int=24, bow=(0, 0, 0), matter='skin', edge=None, notch: float=0.0, rank=None)`: A fin between two lines of points: `root` on the body and `tip` its free edge, both drawn from front to back. `rays`: ribs in it.

## `mech_kit.py`

The mechanics of a road vehicle, part by part (bpy 5): engine, clutch and gearbox, frame, axles and brakes, for the song that builds a car.

Every part remembers when and how it comes: `Mech.part(how)` opens the next part, all that is drawn after it belongs to it. The attribute
`_step` = chapter * 10000 + order * 64 + from (0 above, 1-2 +X -X, 3-4 +Y -Y, 5 low, 6 a stand, 7 the engine's stand) + 8 if it is screwed in, + 16 if it
turns round X once the engine runs, + 32 round Y, + 48 round Z; `apps/web/src/engine/making/mechanics.ts` reads it.

Drawn after photographs of open engines, bare suspensions on their stands and running gear without a body (credits: realistic-objects/MEMORY.md).
Metres, Z up, nose toward +X, the ground at z = 0: the frame of the world's own model of the vehicle, so that both fit without a move.
An engine is drawn round its crankshaft: along X, pulleys at +X, intake on +Y, exhaust on -Y; `k.place(..., turn=90)` lays it across a car.

Constants: `DOWN`, `SCREW`, `SIDE`, `BELOW`, `AHEAD`, `BEHIND`, `SIDE_SCREW`, `STAND`, `CRADLE`, `CHAPTERS`, `ALU`, `IRON`, `STEEL`, `ZINC`, `BLACK`, `RUBBER`, `SATIN`, `COAT`, `RED`, `YELLOW`, `BLUE`, `COPPER`, `BRASS`, `HOT`, `TAU`

- `circle(y: float, z: float, r: float, n: int=24)`
- `around(circles, grow: float=0.0)`: The string pulled tight round wheels (y, z, r): a belt, a chain, the edge of a cover.
- `gear(y: float, z: float, r: float, teeth: int, deep: float=0.004)`
- `rect(w: float, h: float, y: float=0.0, z: float=0.0, r: float=0.012)`
- `engine(k: Mech, n: int=4, cover: str=RED, diesel: bool=False, turbo: bool=True, fan: bool=False, stand: bool=True)`: An engine in line, its crankshaft along X at the origin. Answers where things can be fixed to it.
- `gearbox(k: Mech, x0: float, across: bool, diff: tuple[float, float]=(0.0, 0.0))`: Behind the engine, from `x0` toward -X. `across`: the box of a car whose engine lies across, with the axle's differential at (y, z) `diff`; otherwise a long box with a flange for the propeller shaft. Answers the x of its end.
- `joint(k: Mech, a, b, r: float)`: A universal joint between two shafts: two forks and their cross.
- `propeller(k: Mech, x0: float, z0: float, x1: float, z1: float, r: float=0.036)`: The long shaft to the driven axle, with its joints; a middle bearing when it is long.
- `brake(k: Mech, x: float, y: float, z: float, r: float, caliper: str=RED, front: bool=True, studs: int=5)`: On the -Y side (y < 0, its outer face): hub, vented disc with its bell, caliper, hose.
- `strut(k: Mech, foot, head, spring: float=0.062, color: str=RED, tube: str=YELLOW)`: A damper with its spring round it and the mount that holds the body.
- `front_axle(k: Mech, c: dict)`: Struts, wishbones, steering, brakes and drive shafts of a car whose front wheels steer.
- `rear_axle(k: Mech, c: dict)`: Behind: `beam` (trailing arms and a beam that twists), `links` (three arms a side), `driven` (links, a differential and its shafts).
- `leaf_spring(k: Mech, x: float, y: float, z: float, long: float, leaves: int=7, wide: float=0.07)`: Leaves in a pack, their clips, the shackle; `z`: where the pack lies on the axle.
- `air_spring(k: Mech, x: float, y: float, z: float, high: float=0.26, r: float=0.13)`: A rubber bellow between axle and frame, as under a bus.
- `solid_axle(k: Mech, x: float, r: float, y: float, driven: bool, s: float=1.0, drop: float=0.0)`: The bridge of a heavy vehicle: a beam with its kingpins in front, a banjo with the differential and the half shafts behind. `y`: the face of the hub.
- `heavy_brake(k: Mech, x: float, y: float, r: float, big: float, caliper: str='#3c4249')`: Disc, caliper and air chamber of a heavy wheel, on the -Y side; `y` < 0: the face of the hub.
- `stands(k: Mech, spots)`: The yellow stands the work rests on until it has wheels.
- `radiator(k: Mech, x: float, z0: float, z1: float, wide: float, fans: int=2, to=None, blades: bool=True)`: Core, tanks, electric fans; `to`: the places of the engine its hoses go to.
- `silencer(k: Mech, a, b, r: float, flat: float=0.62)`: An oval box along the pipe from `a` to `b`.
- `exhaust(k: Mech, start, path, box, tails, r: float=0.027)`: From the engine: catalyser, pipe, silencer (`box`: its two ends), tail pipes.
- `battery(k: Mech, x: float, y: float, z: float, s: float=1.0)`
- `ladder_frame(k: Mech, x0: float, x1: float, y: float, z: float, high: float, crosses, color: str=SATIN, wide: float=0.07, kick=None)`: Two rails and their rungs, riveted. `kick(x)`: how much higher the rails are there.
- `tank(k: Mech, x: float, y: float, z: float, size, color: str=BLACK, straps: bool=True)`

### `Mech` (all of `Sculpt`, and)

- `.__init__(chapters: dict[str, int] | None=None)`
- `.begin(chapter: str)`
- `.part(how: int=DOWN, runs: str='')`: `runs`: the axis it turns round once the engine runs, "x", "y" or "z" of the place where it is drawn.
- `.add(v, faces, *a, **kw)`
- `.codes()`: What `_step` says of each part, seen from the vehicle: an engine laid across has its front on one side of the car.
- `.made(name: str)`
- `.sides(build)`: `build()` on the -Y side, then its twin on the other: each has parts of its own.
- `.sized(build, move=(0, 0, 0), s: float=1.0, axes=None)`: `build()` `s` times as large, moved, its three axes laid along `axes` (rows: where X, Y, Z of the drawing go).
- `.strip(path, side, wide: float, deep: float, color: str=COAT, matter: str='paint', closed: bool=False)`: A flat bar bent along a path that lies square to `side`: `wide` along it, `deep` toward the inside of the bend.
- `.across(loop, x, thick, color, matter='steel', holes=(), bevel=0.0)`: A plate square to X, drawn in (y, z).
- `.upright(loop, y, thick, color, matter='steel', holes=(), bevel=0.0)`: A plate square to Y, drawn in (x, z).
- `.flat(loop, z, thick, color, matter='steel', holes=(), bevel=0.0)`
- `.bolt(p, way=(0, 0, 1), r: float=0.008, high: float=0.008, color: str=ZINC)`: A hexagonal head on its washer.
- `.curve(points, r, color, matter='steel', seg: int=12, n: int=7)`: A pipe or a hose through these points, without a corner.
- `.clamp(a, b, r: float)`
- `.bellows(a, b, r0: float, r1: float, folds: int=6, color: str=RUBBER)`
- `.coil(a, b, r: float, wire: float, turns: float, color: str=RED)`: A spring from `a` to `b`; its last turns lie flat.
- `.beam(path, wide: float, high: float, color: str=COAT, matter: str='paint')`: A square tube bent along a path.
- `.link(a, b, r: float=0.014, color: str=ALU, eye: float=0.024, way=(1, 0, 0))`: A suspension arm: a tube with a rubber bush in an eye at each end; `way`: the axis of the eyes.

## `bones_kit.py`

What is under the skin of what floats and flies (bpy 5): frames, stringers, keels, ribs and spars, cut to the very shape of the finished model.

The shape is not measured again: `caught` runs the builder of the model as far as its hull or its cabin and keeps what it was given (the drawing of a
hull, the field of a fuselage, the stations of an envelope). `Hull` and `Body` answer where the skin is; all that is drawn here stays inside it.

Constants: `TAU`, `PRIMER`, `OXIDE`, `OAK`, `UNDER`

- `caught(owner, name: str, build)`: What `build()` gives to `owner.name` the first time it calls it; the rest of the model is not built.
- `skeleton(k: Mech, h: Hull, n: int, color: str, matter: str, wide: float, deep: float, drop: float, stringers=(0.45, 0.75), floors: float=0.35, t0: float=0.03, t1: float=0.965, bulkheads=(), beams: bool=True, inside: float=0.0)`: Chapters `keel` and `frames`: the backbone, then frames from the stern to the bow, their floors, what ties them, the beams of the deck. `inside`: metres the backbone stays off a skin moulded in one piece; else its edge is seen, as on a real one.
- `shores(k: Mech, h: Hull, xs, floor: float, color: str, r: float, high: float=0.4)`: The poles that hold a hull upright until it is closed.
- `belly(k: Mech, h: Hull, color: str, lengths: int=7)`: What the sea hides of a ship, plate after plate.
- `stations_body(st, power: float=2.0)`
- `fuselage_bones(k: Mech, b: Body, xs, inset: float, deep: float, thick: float, angles, color: str=PRIMER, r: float=0.008, n: int=48, matter: str='paint', solid=())`: Frames one after the other, then the stringers that tie them. `solid`: numbers of the frames that are walls.
- `wing_bones(k: Mech, secs, ribs: int, color: str=PRIMER, upright: bool=False, thick: float=0.012, spars=(0.24, 0.66), u0: float=0.03, u1: float=0.97, matter: str='paint', keep: float=0.94)`: Spars first, then the ribs, pierced; `upright`: a fin.
- `cables(k: Mech, path, r: float, color: str=ZINC, pulleys=())`: A control cable, its pulleys where it turns.

### `_Enough` (all of `Exception`, and)


### `Hull`

- `.__init__(builder, depth: float=0.0, run: float=0.2)`
- `.low(t: float)`: The lowest point of the hull there; the belly rises toward the stern, over the screw.
- `.side(t: float, z: float)`: The port side at the share `t` of the length.
- `.at(x: float)`
- `.under(x: float)`: The height of the bottom at `x`, where the stern overhangs too.
- `.frame(t: float, drop: float, inset: float, n: int=13)`: From the keel up the port side, `inset` metres inside the skin.

### `Body`

- `.__init__(field, lo, hi)`
- `.middle(x: float)`
- `.ring(x: float, inset: float=0.0, n: int=48, angles=None)`: The outline there as (y, z), `inset` inside the skin.

## `power_kit.py`

What drives boats, trains and aircraft (bpy 5), part by part as `mech_kit.py` does for cars: ship's gearbox, shaft, screw and rudder, the tall engine of a
cargo ship, a flat four, a turboprop, the core of a jet, the turbine and gearbox of a helicopter, the motor bogie of a metro.

Each is drawn round its own shaft: along X, the way it pushes toward +X. Metres; `Mech.sized` puts it at its place.

Constants: `TAU`, `BRONZE`

- `ring_of_bolts(k: Mech, x: float, r: float, n: int, size: float, way: int=1, y: float=0.0, z: float=0.0)`
- `flange(k: Mech, x: float, r: float, thick: float=0.02, color: str=ZINC)`
- `screw(k: Mech, r: float, blades: int=4, color: str=BRONZE, hub: float=0.17)`: A ship's propeller at the origin, its boss along X; wide blades that twist.
- `trestle(k: Mech, x: float, y: float, top: float, floor: float, long: float, wide: float, r: float=0.022)`: What an engine is put together on, in the workshop; it goes once the frame is there to take it.
- `reducer(k: Mech, x: float, s: float=1.0)`: The ship's gearbox behind an engine whose flywheel is at `x`: housing, cooler, flange. Answers the x of the flange.
- `shaft_line(k: Mech, a, b, r: float, color: str=STEEL, bearings: int=2, tube: float=0.35)`: From the gearbox `a` to the screw `b`: coupling, shaft, bearings on their blocks, the tube through the hull and its gland.
- `rudder(k: Mech, x: float, y: float, z0: float, z1: float, chord: float, top: float, color: str, tiller: float=0.0)`: A blade hung on its stock, `x` the axis; the stock goes up to `top`, with its quadrant.
- `nozzle(k: Mech, x: float, y: float, z: float, r: float, color: str)`
- `cathedral(k: Mech, n: int=6, paint: str='#7f9a86')`: The engine of a cargo ship: two strokes, as tall as a house. Its crank at the origin, `n` cylinders along X, 1 m from one to the next.
- `boxer(k: Mech, fire: float=-0.42)`: A flat four cooled by the air, its crank at the origin, the propeller's flange at x = 0.34; held by its mount to the wall at x = `fire`.
- `stages(k: Mech, xs, r0, r1, blades: int=30, color: str='#9aa1a6')`: A drum of short blades: a compressor or a turbine.
- `turboprop(k: Mech)`: 1.45 m of turbine: gears in front (+X), exhaust stubs behind them, burner, compressor, accessories at the tail.
- `jet_core(k: Mech, r: float=0.52)`: The heart of a jet behind its fan: low and high compressors, burner, turbines, casing with its pipes; from x = 0.5 back to -2.0.
- `fan_mount(k: Mech, r: float)`
- `turboshaft(k: Mech)`: A small turbine on a deck, its power out in front (+X): 0.95 m long.
- `rotor_head(k: Mech, z0: float, z1: float, blades: int, R: float, hub: float, color: str='#24282c')`: Main gearbox at the origin's foot, mast up to `z1`, swash plate, head, then the blades, one a part.
- `geared_axle(k: Mech, x: float, s: int, z: float=0.36, motor: float=0.48)`: The great wheel of an axle at `x`, the pinion of its motor `motor` metres toward `s`, their case, brakes on their discs.
