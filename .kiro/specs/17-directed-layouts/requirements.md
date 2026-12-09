# Requirements — 17 directed layouts

The AI World Director writes where the objects of a world stand for one song, one template and one base plan. The
layout is computed once per combination, stored, and reused until the user regenerates it or edits it.

## 1. One layout per (song, template, plan)

1.1 When the user plays a song with a template and a base plan, the web asks the director for the layout of that
combination. Another template or another plan is another combination and gets its own layout.
1.2 A world kind without a town base (reef, realm, open plate) ignores the base plan: its combinations are keyed with
no plan, so changing the plan does not call the model again.
1.3 The open plate (no grounded object, no town) needs no layout.

## 2. Persistence

2.1 The first layout of a combination is stored on the server (project: per project; demo song: per audio hash) with
the provider, the model and the prompt version that wrote it.
2.2 A stored layout is returned as is: no model call, no spend.
2.3 A stored layout carries a world seed, so the world (spots inside patches, lots of a town) is the same on every play.
2.4 Regenerate: the user can ask for a new layout of the current combination; it replaces the stored one.
2.5 Edit: the owner of a project can save a modified layout (patches moved, steps reweighted, objects placed by hand);
an edited layout is kept as is and only a regenerate replaces it. The demo song's layouts cannot be edited.
2.6 A stored layout is validated again when it is read (schema, kinds of the template's inventory).

## 3. Realistic layouts

3.1 The prompt names the world kind (reef, realm, town, city) and the base plan, and gives each object its role,
including the town class of a town recipe (building, garden, monument, roadside).
3.2 Reef and realm: patches by theme, the heart (keep, village) near the centre, the outskirts outwards, no overlap.
3.3 Town and city: a sequence of the objects the plan places, each step may name the district it stands in
(`core`, `mid`, `edge`): the chapel and the keep near the centre, windmills and farms at the edge.
3.4 The mock director writes the same kind of layout without a model (deterministic per song, template and plan), so
the world is realistic when the model is unreachable or over its spend cap.
3.5 Model output stays data: validated, unknown kinds dropped, an invalid layout falls back to the mock.

## 4. Spend

4.1 The director's model is `META_DIRECTOR_MODEL` (default `muse-spark-1.3-contributor`).
4.2 The per-song spend cap (`META_SPEND_CAP_USD`) defaults to 10 USD, so that one song can get the layouts of all its
combinations; a stored layout costs nothing.
