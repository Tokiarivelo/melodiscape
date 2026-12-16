"""Part modellers for a chibi figure built on the grid sheet (one module per body part).

Every module works in head units on one frame (face along +X, the figure's left +Y, Z up, chin at z = 0, hair top at
z = 1; s = 1 - z is the share from the hair top) and on one measurement sheet (`sheet.measure`). A part is a margin
field: > 0 inside, in head units, so parts combine by max (union), min (intersection) and offsets (inset, relief),
and each part is meshed and coloured on its own (`volume.py`). Head parts: skull, hair, ears, eyes, mouth, collar.
"""
