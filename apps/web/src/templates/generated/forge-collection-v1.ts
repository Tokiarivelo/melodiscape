// GENERATED — do not edit. Source: apps/api/music_world/schemas (run `make schemas`).

import { z } from "zod"

export const ForgeCollectionSchema = z.object({ "schema": z.literal("music-world.forge-collection.v1").default("music-world.forge-collection.v1"), "items": z.array(z.object({ "objectId": z.enum(["iron-warden","lyra-strand","bassbreaker","echo-fox","hollow-regent","lion-study","cottage","lighthouse","townhouse","music-box"]), "family": z.enum(["sculpt","build","assemble"]), "title": z.string().min(1).max(40), "rim": z.string().regex(new RegExp("^#[0-9a-fA-F]{6}$")).default("#58f0a0"), "blockMaterial": z.enum(["stone","clay","wood","ice"]).default("stone"), "seed": z.number().int().gte(0).lte(2147483647).default(0), "songId": z.union([z.string().max(64), z.null()]).describe("Project id of the song; none for the demo.").default(null), "songTitle": z.string().min(1).max(120), "id": z.string().max(64), "createdAt": z.string().describe("ISO 8601 UTC.") }).strict()).max(200), "limit": z.number().int().gte(1).lte(200) }).strict()
export type ForgeCollection = z.infer<typeof ForgeCollectionSchema>

export const ForgeCollectionSchemaId = "music-world.forge-collection.v1" as const;
