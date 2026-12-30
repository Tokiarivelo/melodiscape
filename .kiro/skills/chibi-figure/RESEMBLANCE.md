# Resemblance: a chibi that is this person, and as beautiful

Asked by the owner for generation 18 ("the likeness must strike, as the original person"). Read it whenever the picture shows a face: a photograph, an advertisement, a sheet with a realistic face.
A chibi changes proportions, never features. What makes somebody recognised is a short list, in this order; a fault high in the list is not paid back by care lower down.

## 1. Before drawing: the list of what is hers or his

Look at the picture enlarged and write, in the brief's notes, **five to seven signs, the strongest first**, each with what would betray it. For Nofy: the lavender bob that turns in at the jaw; the white band and round disc with a blue
edge; the blue eye under indigo shadow with a wing; the straight nose with its tip a little up; full mauve lips, the lower one larger; pale skin with cold light on the brow; silver cloth.
Give time in that order: hair and what is on the head are half of a likeness, seen from across the room, before any eye.

## 2. The photograph is read at its own angle

1. **Find its camera**: turn (`az`), height (`el`) and the lean of the head (`roll`). A person who lifts the chin is not "a profile": Nofy's was 72 degrees, chin up by 13. Turn the points back round the eye before measuring anything.
2. **A profile is the best thing to be given for a face**: it holds the line of nose, lips, fold and chin, and the true height of each, which a front view hides. Write them as shares (`src/face.py` of gen18): *down*, from the eye's line (0) to under
   the chin (1); *out*, in front of the root of the upper lip. **These shares are kept on the chibi, unchanged.** They are the person.
3. **What a chibi changes: the eyes, larger (1.5 to 2.1 times), and the head against the body.** Not the length of the nose, not the place of the mouth, not the ratio of the lips. The slant of the lids, the part of the iris they cover and the brow's line stay too.
4. The middle line goes into the model as numbers: class `Profiled` (`cast/gen18.py`), a `Traced` face whose bridge, tip, lips, fold and chin stand as far out as on the photograph.
5. **Two rulers must meet**: what is traced follows the drawing's sight (looking down 9 degrees, a point 120 units in front lands 6 lower), what is sculpted from the profile does not. Shift the second by that much (`LOWER`), or the nose is short and the upper lip long.
6. A front view that nobody saw is a guess: say so, and keep it plain (both eyes alike, no smile that is not in the picture).

## 3. The drawing and the image model

The image model gives a pretty face that is nobody's, every time (gen16, gen18). Use it for cloth, light and body. **Then lay the measured face over it by script** (`src/repaint.py`), from the same file the model reads (`<gen>-face.json`): drawing and model cannot disagree.
Look also for what it added (a second band over the crown, gloves) and take it out.

## 4. The ruler: the photograph's own camera

`$PY -m morpho.photoangle MODEL.blend OUT.png --photo CROP.png --az -72 --el 2 --roll -13 [--more=0,0,0/-45,2,0]`

Judged from the front, a figure made after a profile always passes: nobody can say it is wrong. Beside the photograph, at the same angle and size, five faults are seen in a minute. **Do it at each round, from the first grey hair on**, and correct the largest one only.
No number replaces it: the outline score is taken against the drawing, which is a chibi, not against the person. Look in this order: outline of hair and head-dress, colours in large patches, eye, nose to chin, small things.
Not done before somebody who does not know the project would put the two pictures together without being told.

## 5. Beauty is mostly these

| Seen | Cause, and cure |
|---|---|
| A doll, not her | Round eyes in the middle of the lids. Almond with the outer corner higher, a third of the iris under the upper lid, one heavy lash line that ends in a wing |
| A dead look | One round white dot. Copy the light that is in the photograph's iris (a crescent here), on the same side in both eyes, the iris dark on top and clear below |
| Make-up like bruises | One flat colour. Two shades over the lid (dark at the lashes, violet above), a thin rose under the eye, all faded; **and on the closed lid** (`FACE = dict(lids=(high, low))` in the cast module), or she blinks as somebody else |
| Lips stuck on | They need their real height, a dark line between, two tones, and a skin that rises softly round them |
| A chin like a shelf | The under side of the jaw was a plane. One rounded surface, higher towards the neck, that leaves the cheeks alone. It must be cut in every block of the mesh: a field that returns early for "nothing of the face here" left a thorn of skin under the jaw |
| Hair like a helmet | Large locks of one colour. Twenty locks a side with 2 units between neighbours, ten thin pale hairs over them, and a **broad ring of light** on the crown broken by the strands |
| Hair like a leopard | Noise read in space. Draw it along the hair: fast from strand to strand, slow from crown to ends (`gen18.along`) |
| A hole between face and side hair | A second row, darker, inside the first, close to the cheek (`gen18.under`) |
| Pretty, close, and still not her | **The hair hid half of the face.** On the photograph it starts at the disc and runs aslant to the jaw; the whole cheek is free. Seen only when both pictures lay side by side, after every other check had passed. Where the face is open is a sign of its own: compare the area of skin |
| Tips of hair that end above the band | A lock that goes under something must go on under it, then stop |
| A head-dress in pieces | Band and discs are one outline read on the photograph, with one edge of light around both |
| Colours that are not hers | The picture has a blue light on it. Take the colour where the light is neutral, keep the tint as a light painted on the brow, not in all the skin |
| Light that does not shine | Material `neon` (gives light) for edges, `foil` for pearl cloth (`figure.py`) |

## 6. Whose face it is

- A picture of somebody else (advertisement, film): the photograph, its crops and the pictures of § 4 stay out of git. "Not MIT", moderators' gallery only, not in the public song cast, not in the shared arena page. Say it in the README and in the answer.
- A private person: at their wish only. A child: no fight, no powers, no wardrobe.
- Say what was guessed: from one profile, that is the front view, the other side, the back, the body and the clothes.
