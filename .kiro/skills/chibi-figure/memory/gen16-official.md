---
id: gen16-official
name: A head of state in full dress, true proportions
date: 2026-12-27
kind: real public figure, nothing of the likeness in git
input: an official portrait (bust, 3/4 light), a 261 x 193 standing photo, then six free photos of the face at other angles, one a near profile
module: none
moves: none, on purpose
outline: 0.978
triposr: 0.969/19.7
colour: 16.0 (skin darker than the over-lit portrait, on purpose)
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
- "Changing the side view broke the front view" (owner): a push for the profile must sit ahead of the front outline. Look at front, side and both 3/4 after every change of either.
- One portrait had taught wrong things: nostrils open to the front, thick wide lips, arched brows, staring eyes, pale skin, all with an outline of 0.977. **Three more photos at other angles showed them at once**: place 14 landmarks on each,
  fit one camera a photo, render the model in it, look side by side. Ask for, or find, such photos before the first model, not after the third correction.
- At 13 degrees of turn, depth cannot be solved (nose tip 20 units off between two fits): use such a photo to look, a true profile to measure.
- **A profile invented from the front was wrong everywhere**: chin 15 units too far forward, nose tip 9 too long, no step between brow and nose root, nape 40 units too thin, nape hair 20 too high. One profile photo 85 pixels high from pupil to chin was enough:
  read 23 points of its outline, fit the camera on the midline only (`mean gap` 2.2 units), copy the line. Give the fit bounds (scale, pitch, roll): landmarks alone put the camera 23 degrees above, and a free scale ran away.
- Which way is level: the arm of the glasses on a three-quarter photo. Ears and eyes alone left 7 degrees of doubt.
- A retouched portrait lies about colour: take the skin from candid photos.
- Print at 180 mm: the coat, head and trousers are solids, but frame, sash, cuffs, collar band and chain are 0.2 to 0.4 mm plates, hair locks and brows open ribbons. Union them as SDF grids (`ai/print_solid.py`): offset the closed thin ones, dilate the open ones from surface points; a random point cloud with spacing under a third of the radius is smooth, at half it is lumpy.

## Numbers to reuse
- Mouth half width 47 for a pupil distance of 115; lids open 10.5 units, not 13; brows' top 25 over the pupils, nearly straight.
- 7.3 heads; shoe 0.14 of the height; eye opening 46 units and iris radius 9.7 on a head 242 wide.
- Head turned 7, pitch 10, tilt 0.7: fitted on the portrait, not guessed.

## Left
- Guessed, no photo shows them: back of the head and body, hands, shoes, trousers below the knee, the engraving of the medals.
