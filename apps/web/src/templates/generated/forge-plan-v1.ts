// GENERATED — do not edit. Source: apps/api/music_world/schemas (run `make schemas`).

import { z } from "zod"

export const ForgePlanSchema = z.object({ "schema": z.literal("music-world.forge-plan.v1").default("music-world.forge-plan.v1"), "objectId": z.enum(["iron-warden","lyra-strand","bassbreaker","echo-fox","hollow-regent","lion-study","cottage","lighthouse","townhouse","music-box"]), "family": z.enum(["sculpt","build","assemble"]), "rim": z.string().regex(new RegExp("^#[0-9a-fA-F]{6}$")).describe("Colour of the rim light and the glowing accents."), "blockMaterial": z.enum(["stone","clay","wood","ice"]), "title": z.string().min(1).max(40), "seed": z.number().int().gte(0).lte(2147483647), "provider": z.enum(["mock","muse"]).default("mock"), "model": z.string().max(64).describe("Model id, or the mock's version.").default("forge-mood-1") }).strict()
export type ForgePlan = z.infer<typeof ForgePlanSchema>

export const ForgePlanSchemaId = "music-world.forge-plan.v1" as const;
