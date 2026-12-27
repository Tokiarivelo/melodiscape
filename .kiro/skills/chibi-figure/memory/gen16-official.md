---
id: gen16-official
name: A head of state in full dress, true proportions
date: 2026-12-27
kind: real public figure, nothing of the likeness in git
input: an official portrait (bust, 3/4 light) and a 261 x 193 standing photo
module: none
moves: none, on purpose
outline: 0.977
triposr: 0.969/19.7
colour: 13.2
start_from_it_when: a real adult with a body of true proportions, glasses, combed short hair, a uniform, a sash, a chain or medals
---

## Asked
"Not a chibi, but the methods will be the same; as faithful as possible." A statue: standing, arms down, plinth with a name plate. No fight, no powers, no gallery.

## Do it again
No photo, module or model here on purpose. The gates of `SKILL.md` § 2 as they are, the figure at 7.4 heads: TripoSR on the head, the bust and the standing photo, the brief, then one head module (`oval.py` rows, `head.py` lids and ears)
and one body module in the portrait's own pixels. Build the head, the eyes with the glasses, the hair and three body groups as six processes, then `morpho.join`. A full fine build takes 3 to 4 minutes, one round on the head 2.

## What worked
- One comparison picture after every change: photo, model through the photo's camera, photo's edges drawn on the model. It found every fault the score did not.
- Glasses traced on the photo in the lens plane, then the frame wiped off the pigment with a wider mask; a coloured glint on one lens takes the other lens's skin.
- Photo pigment as a ratio to its own blurred light, times one skin colour: no light is painted twice. The colour blocks of a JPEG go when only brightness keeps the detail.
- Short combed hair: a mass, then 3000 locks along a flow field with a parting; thickness grows from zero at the hairline.
- Medals and chain links as small solids laid along a curve on the coat, not as colour.

## What failed, and what fixed it
- He looked like a boy with an outline of 0.977: the eye openings were 1.35 times too wide and the iris 1.2 times too large. Measure the opening, the iris and the brows at eight times, for each eye, before any other likeness work.
- Smears by the mouth and under the nose: the photo projected on skin that turns away. Fade it there and paint nostrils and corners from the model.
- Locks flew at the crown: a flow field has no direction at the pole; blend it into an ellipsoid and drop dead strands.
- Hair like a visor, puffy shoulders, a neck too thin for its collar: look at 3/4 clay from both sides first.
- "The neck is very long, the face is flat from the side" (owner): an outline of 0.977 from the front says nothing of depth. Measure chin to collar on the photo (34 units, the model had 46), and draw the profile: forehead, bridge, tip 20 mm out, lips, chin.
- Side walls: rows squarer than 2.2 make a box; cheekbone, hollow under it and jaw angle are three soft pushes placed in 3D.
- Heels stood behind the trousers: the shoe was placed on the leg's axis. Keep a third of it behind the axis, and give the hem more depth.

## Numbers to reuse
- 7.3 heads; shoe 0.14 of the height; eye opening 46 units and iris radius 9.7 on a head 242 wide.
- Head turned 7, pitch 10, tilt 0.7: fitted on the portrait, not guessed.

## Left
- Guessed, no photo shows them: back, true profile, hands, shoes, trousers below the knee, the engraving of the medals.
