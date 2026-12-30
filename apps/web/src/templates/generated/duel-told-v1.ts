// GENERATED — do not edit. Source: apps/api/music_world/schemas (run `make schemas`).

import { z } from "zod"

export const DuelToldSchema = z.discriminatedUnion("kind", [z.object({ "kind": z.literal("entered"), "side": z.number().int().gte(0).lte(1).describe("0 made the room and makes the offers, 1 came by link.") }).strict(), z.object({ "kind": z.literal("other"), "here": z.boolean() }).strict().describe("The other one is here or not. Said again as \"here\" when it came back on a new line: side 0 then offers again."), z.object({ "kind": z.literal("offer"), "sdp": z.string().min(1).max(16000) }).strict(), z.object({ "kind": z.literal("answer"), "sdp": z.string().min(1).max(16000) }).strict(), z.object({ "kind": z.literal("candidate"), "candidate": z.string().max(1000), "sdpMid": z.union([z.string().max(64), z.null()]).default(null), "sdpMLineIndex": z.union([z.number().int().gte(0).lte(64), z.null()]).default(null), "usernameFragment": z.union([z.string().max(256), z.null()]).default(null) }).strict().describe("One way to reach a device (`RTCIceCandidateInit`); an empty `candidate` says that there are no more."), z.object({ "kind": z.literal("closed") }).strict().describe("Last message: one of the two left for good, or the room is over.")]).describe("From the server to a device.")
export type DuelTold = z.infer<typeof DuelToldSchema>

export const DuelToldSchemaId = "music-world.duel-told.v1" as const;
