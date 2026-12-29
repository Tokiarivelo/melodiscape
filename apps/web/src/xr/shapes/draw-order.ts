/**
 * In which order the solid things of a world are drawn (`renderOrder`): what stands near the viewer first, then what it is most often hidden by. A pixel that is already
 * covered by something nearer costs nothing; the other way round, a phone worked out the mountains, the land and the sky behind every house. The picture is the same.
 * See-through things (glass, glows, shadows on the ground) are drawn after all of them, in an order of their own.
 */
export const DRAW_ORDER = {
  /** The cabin round the viewer who rides. */
  cabin: -1,
  /** Models by distance: this much later for each lighter level (`lod-twins.ts`). */
  level: 0.1,
  /** Leaves, after every wall; the colour of what has holes comes this much after its outline (`depth-first.ts`). */
  leaves: 0.6,
  colour: 0.2,
  /** Streets, squares, rivers, bridges. */
  ground: 1,
  /** The land round the town, its woods, its own mountains. */
  land: 2,
  woods: 3,
  heights: 4,
  /** The open land of the world and the range at its end. */
  plain: 5,
  range: 6,
  sky: 9,
} as const;

/** GLSL: puts a sky at the very end of the depth, so that it may be drawn last and hides nothing. */
export const AT_THE_END = 'gl_Position.z = gl_Position.w;';
