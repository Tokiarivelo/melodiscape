/**
 * The terms of `docs/game-dev-terms.md` the world adds to its pictures. All on; one can be switched off in development
 * (`__mwLook`, `scripts/look-shots.mjs --compare`) to photograph the same instant without it.
 */
export const LOOK = {
  /** 5. Shadows fitted round the viewer, soft at the edge of their map, as dark as the hour says. */
  shadow: true,
  /** 10. An air that takes the colour of the sky behind it and lies on the ground. */
  air: true,
  /** 6. The sun through the leaves. */
  leaves: true,
  /** Blades of grass round a walker. */
  grass: true,
  /** Several samples a pixel, on a machine that has the time (`post/smooth-edges.ts`); `always` for a photograph. */
  edges: true as boolean | 'always',
  /** 4. Dark where things touch. */
  contact: true,
  /** 18. Shafts of the sun between what hides it. */
  shafts: true,
  /** 19. The colours of the hour, developed like a film. */
  grade: true,
};
export type LookTerm = keyof typeof LOOK;
