'use client';

import { useState } from 'react';
import { hashSeed } from '@/engine/prng';

const UINT32 = 0x100000000;

/** A random salt, so two page loads never replay the same sequence of arrangements. */
export function randomSalt(): number {
  return Math.floor(Math.random() * UINT32);
}

let loadSalt: number | null = null;

/**
 * The salt of this page load: drawn on first use and kept across client-side navigation. The shared player keeps a run
 * going while the play page unmounts (library, mini player); coming back mounts the page again, and a salt drawn per
 * mount would rebuild the world of the same run with another seed (the city rearranged mid-song). A reload draws anew.
 */
export function pageLoadSalt(): number {
  loadSalt ??= randomSalt();
  return loadSalt;
}

/**
 * World seed of one run of the song: a new one for every run (each Play from the beginning), so the objects of the world are arranged differently each time. The world
 * shown before the first Play is already the one of the first run: pressing Play builds nothing again (a phone would stop for seconds, and who drives would lose their
 * vehicle). Pausing and resuming keeps it, and so does leaving the play page and coming back during the run (`pageLoadSalt`).
 * The world stays a pure function of (analysis, template, seed): only the seed changes.
 */
export function usePlaySeed(run: number, baseSeed: number, salt: () => number = pageLoadSalt): number {
  const [pageSalt] = useState(salt);
  return hashSeed((baseSeed ^ pageSalt) >>> 0, `run:${Math.max(1, run)}`);
}
