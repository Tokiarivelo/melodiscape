// GENERATED — do not edit. Source: apps/api/music_world/schemas (run `make schemas`).

import { z } from "zod"

export const ChibiCastSchema = z.object({ "members": z.array(z.object({ "id": z.string(), "title": z.string().max(120), "modelUrl": z.union([z.string(), z.null()]).describe("Served by `GET /api/chibi/cast/{generation}/{file}` (public); null when it only fights."), "yaw": z.number().int().gte(-180).lte(180).default(0), "detailUrl": z.union([z.string(), z.null()]).default(null), "placeUrl": z.union([z.string(), z.null()]).default(null), "fightUrl": z.union([z.string(), z.null()]).describe("The light version for the duels.").default(null), "movesUrl": z.union([z.string(), z.null()]).describe("The short moves of a duel: joints and clips only.").default(null), "portraitUrl": z.union([z.string(), z.null()]).default(null) }).strict().describe("A character anyone may see: a song can make and move it, or it only fights.")) }).strict().describe("The characters anyone may play a song with or fight with, oldest first.")
export type ChibiCast = z.infer<typeof ChibiCastSchema>

export const ChibiCastSchemaId = "music-world.chibi-cast.v1" as const;
