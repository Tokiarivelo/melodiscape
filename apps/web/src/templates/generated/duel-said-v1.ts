// GENERATED — do not edit. Source: apps/api/music_world/schemas (run `make schemas`).

import { z } from "zod"

export const DuelSaidSchema = z.discriminatedUnion("kind", [z.object({ "kind": z.literal("enter"), "token": z.string().min(1).max(64) }).strict().describe("First message of a line."), z.object({ "kind": z.literal("offer"), "sdp": z.string().min(1).max(16000) }).strict(), z.object({ "kind": z.literal("answer"), "sdp": z.string().min(1).max(16000) }).strict(), z.object({ "kind": z.literal("candidate"), "candidate": z.string().max(1000), "sdpMid": z.union([z.string().max(64), z.null()]).default(null), "sdpMLineIndex": z.union([z.number().int().gte(0).lte(64), z.null()]).default(null), "usernameFragment": z.union([z.string().max(256), z.null()]).default(null) }).strict().describe("One way to reach a device (`RTCIceCandidateInit`); an empty `candidate` says that there are no more."), z.object({ "kind": z.literal("leave") }).strict().describe("Leaves for good: the room is closed for both.")]).describe("From a device to the server. Offers, answers and candidates are handed to the other one as they are.")
export type DuelSaid = z.infer<typeof DuelSaidSchema>

export const DuelSaidSchemaId = "music-world.duel-said.v1" as const;
