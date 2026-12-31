/**
 * The numbers of the fight, all whole: ticks (60 a second), thousandths of a fighter's height, thousandths of a share. Tuned by playing, here and in `sheet.ts` only.
 * Two devices must have the same ones: `RULES_VERSION` goes with every match and every replay.
 */
export const RULES_VERSION = 3;
export const TICKS = 60;

export const RULES = {
  health: 1500,
  /** Half of the stage, and half of the room a body takes. */
  stage: 2600,
  body: 290,
  /** Where they stand when the fight begins. */
  start: 550,

  walk: 13,
  back: 10,
  dash: { by: 48, ticks: 14, acts: 6 },
  backdash: { by: 44, ticks: 18, acts: 9 },
  /** The same direction twice within this time. */
  twice: 12,
  /** What a blow given in the air to somebody in the air gives back of the jump. */
  hang: 34,
  jump: { up: 66, along: 17, falls: 4, land: 4 },
  /** What is left of a push after each tick, in 256ths. */
  slows: 214,

  /** A button pressed this early still counts; two pressed this close are together. */
  early: 8,
  together: 4,

  /** Guard pressed at most this long before the blow parries it; pressing again and again does not help. */
  parry: { early: 6, again: 24, opens: 34 },
  guard: { most: 1000, heals: 4, waits: 90, dazed: 80 },
  /** Of the damage of a power, what goes through guard. */
  chip: 100,
  throwBreak: 14,
  escape: { early: 10, full: 1080, ticks: 20, behind: 620 },

  power: { bar: 1000, most: 3000, given: 1400, taken: 900, guarded: 400 },
  awakening: { under: 300, ticks: 600, damage: 1100, power: 3, burst: 34, safe: 22, blow: 8, reach: 1150, push: 70 },

  /** What each blow of a combo is worth, and the least of a power and of an ultimate. */
  worth: [1000, 1000, 850, 720, 600, 500, 420, 350, 300, 250, 200],
  powerWorth: 400,
  counter: { damage: 1200, stun: 8 },
  punish: { damage: 1100, stun: 4 },
  /** Points in the air: over the limit nothing touches somebody who falls. */
  juggle: 7,
  /** A combo on the ground ends here: the blow throws. */
  longest: 12,
  wall: { speed: 34, ticks: 34 },

  /** Speed of somebody thrown to the floor, and what the floor gives back, once a combo. */
  slam: -52,
  bounce: 38,

  /** How many marks the place keeps; what a fall is worth for each unit of its speed, what a throw to the floor, a hold and a heel add, how far in front the heel is. Nothing of it changes the fight. */
  scars: { most: 14, fall: 6, slam: 260, hold: 220, wall: 800, stamp: 330, heel: 420 },

  floor: { least: 14, most: 44 },
  rise: 20,
  roll: { ticks: 26, by: 26 },
  safe: 8,

  /** How long a blow holds both still: at the least, and more with its power. */
  stop: { least: 3, most: 9 },
  /** Ticks of the entrances that are always seen. */
  entrances: 20,
  /** Between the end and the victory. */
  after: 50,
} as const;
