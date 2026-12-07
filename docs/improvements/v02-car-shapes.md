# Car shapes pass (street cars and the ride roadster)

**What:** `scripts/blender/build_cars.py` (hatchback, saloon, SUV, city car) and `build_ride_car.py` (drive view roadster, same body loft).
- Body loft: 88 stations (was 64), a shoulder crease above the door midline with a tuck to the belt line.
- Glass: thin painted A and C pillars; the glass now wraps round the raked windscreen and rear window corners (no more painted triangles).
- Wheel arches: dark folded edge painted round each arch; the SUV black disc that hid its wheel faces is removed.
- Lamps: flatter housings and lenses, flush with the nose and tail.
- Budget raised to about 10 800 triangles per car (the Quest budget is suspended in `tech.md`); asset test caps raised knowingly.

**Not done:** no third-party model is downloaded (project rule: models are built from primitives, photos only read for proportions).
**Not seen:** the lit result in the app (Walk and ride view), day/night/rain. Stray single-face paint quads remain at the pillar corners in the preview.

## Pass 2: panel separations, lamps, tyres on the road, object inventory

- **Bodies** (`build_cars.py`): the body loft is plain paint; glass, seals, lamps, grilles and shut lines are thin slabs laid
  on the body surface (`patch`, `line`, helpers `Car.side_x / top_z / end_y`), so their edges are crisp. Side windows sit
  in black seals between the pillars (black B pillar), the windscreen and rear glass are inset from the body edges.
  Bonnet, boot (saloon) or tailgate (hatch, SUV, city car) and door shut lines, recessed handles, fuel flap.
  Lamps are flush clusters with a black frame: LED bar and two projectors at the front, light bar, dark band and reversing
  lamp at the back; the Fiat 500 keeps round lamps and its body-coloured tail lamp centre. About 17 000 triangles a car
  (not decimated); asset caps raised knowingly (`asset-budget.test.ts`, `model-catalog.test.ts`).
- **Tyres sunk in the road**: cars stood at y = 0 while the asphalt is drawn 9 to 15 mm higher. Traffic now stands on
  `STREET_TOP_Y` (`engine/city.ts`) and road cars on `ROAD_TOP_Y` (`engine/roads.ts`). Seen in the app: tyres on the asphalt.
- **Object inventory** (`features/world-view/components/InventoryPopover.tsx`, `xr/object-inventory.ts`, handle
  `objectInventory()` / `focusObject(id, index)`): the "Objects" button lists every kind and body variant with its count;
  picking one flies the explore camera close to it (`flyTo(..., back)`, `setNavMinDistance` lets it come closer than the
  usual minimum until the next mode, preset or reset), previous / next step through its instances; drag to orbit round it.
- Seen in the app (Living City, Explore): sedan, SUV and city car framed one by one. Not seen: night and rain, close-ups
  of every side at full size, the hatchback.

## Pass 3: object viewer page (replaces the in-world focus)

The in-world focus of pass 2 was slow (the whole world is redrawn while orbiting) and missed moving cars (the camera
eased to where the car was). It is removed (`focusObject`, `setNavMinDistance`, the `flyTo` back factor).

- **Object page** `/objects` (`app/(bare)/objects/page.tsx`, feature `features/object-viewer`): every model of
  `public/models` by category (vehicles, buildings, plants, animals, sea life, street and signs, props, funfair, sky;
  `xr/object-catalog.ts`, `object-catalog.test.ts` checks the list matches the folder). One model at a time in a light
  stage (`xr/object-viewer.ts`): no world, no music, a frame drawn only when the view changes; the materials of the world
  (car paint shader, building window shader, polished PBR with the sky), orbit, fixed views (three-quarter, front, back,
  left, right, top), car paints, triangle count, previous / next. `?model=<file>` preselects, `?only=a,b` keeps a world's files.
- **World inventory** ("Objects" in the world): the objects present now, by category, one row per model file; each row
  opens the object page in a new tab, limited to that world's objects. Procedural shapes (no model) are counted apart.
  The list is what is built now: play the song to see all of it.
- Seen in the browser: sedan (all sides, red paint), city bank, tree, shark; the world list and its links.
  Not seen: phones (375 px), the three themes, every model.

## Pass 4: bumpers and flat noses

- **Aircraft nose fixed**: the body loft narrowed to a point at both ends, so the bonnet and the bumper met in a vertical
  crease in the middle of the nose. The plan now keeps a share of the width at each end (`end_front` 0.8, `end_rear`
  0.84; SUV 0.84 / 0.88) and closes it with a flat face in concentric rings: a real bumper face with rounded corners.
- **Buried details fixed**: `Car.end_y` (the nose and tail surface at a height) stopped at the wheel-arch cut-out and
  returned points 1.3 m inside the car, so the lower grilles, fog lamps and plates were hidden. It now scans from the
  end, bounded by the sill line.
- **Bumpers** (`bumper()`): shut line across the face and along the wing to the arch, black lip along the bottom, round
  fog lamps in chrome rings at the front, red reflectors at the rear corners. SUV: slim upper grille, big trapezoid
  lower grille, silver skid plates (the bat-shaped grille is gone). Fiat 500: headlamps lowered off the bonnet edge.
- **Arches**: the jagged black arch colouring is replaced by a clean arc laid on the wing (`arch_trims`: 3 cm lip,
  8.5 cm cladding on the SUV); the SUV sill band follows the sill line, not the arch cut-out.
- Glass slabs finer and lifted (no paint showing through at the top corners). Rear plates show the EU band on the left.
- About 24 000 triangles a car, never decimated; caps raised knowingly. Preview views `front`, `rear`, `low3q` added to
  `preview_models.py`. Seen in the object page: all four from the front, three-quarter and rear.

## Pass 5: smooth surfaces and lines

The owner saw wrinkled lines and wavy reflections. Causes and fixes (`build_cars.py`, also used by `build_ride_car.py`):
- `interp` eased each segment with a cosine, which stops flat at every key point: the roof, bonnet and belt lines had
  small steps that the reflections showed as ripples. It is now a monotone cubic spline (Fritsch-Carlson): it flows
  through the key points with no overshoot.
- The section was a 13-point polygon: the sides turned in facets and the shut lines kinked at each corner. `Car.profile`
  now cuts its corners once (`chaikin`); `Car.control` keeps the polygon for the glass edge (`corner_x`).
- 100 body sections (76 before); shut lines sampled with at least 24 points and lifted 3 mm.
- The black B pillar no longer sticks above the window seal (the "T" at the roof).
- About 34 000 triangles a car (1.2 MB), the roadster 17 000; never decimated; caps raised knowingly.
Seen in the object page: the sedan, SUV, hatchback, city car and roadster from three-quarter and side.

## Pass 6: back link on the object page

The object page had no way back. It now starts with "Back to the world" (the world's path and query, passed as `from`
by the world's inventory links) or "Back to the library" when it was opened directly. `safeBackHref` keeps only a path
of this site (no `//host`, no other scheme), so the parameter cannot send a visitor elsewhere. Seen in the browser:
world → object page → back to the same world.
