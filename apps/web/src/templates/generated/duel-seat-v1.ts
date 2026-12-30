// GENERATED — do not edit. Source: apps/api/music_world/schemas (run `make schemas`).

import { z } from "zod"

export const DuelSeatSchema = z.object({ "room": z.string().max(32).describe("What the link carries."), "side": z.number().int().gte(0).lte(1).describe("0 made the room and makes the offers, 1 came by link."), "token": z.string().max(64).describe("Proves the place, also when coming back; never in an address."), "iceServers": z.array(z.object({ "by": z.enum(["own","cloudflare"]).describe("Whose it is: the players may choose between the two."), "urls": z.array(z.string()).min(1).max(4), "username": z.union([z.string().max(256), z.null()]).default(null), "credential": z.union([z.string().max(256), z.null()]).describe("Dies with the room.").default(null) }).strict().describe("`RTCIceServer`: tells a device its public address, or carries the fight when no direct way exists.")).max(4).describe("Empty: devices of the same network only."), "closesAt": z.string().datetime({ offset: true }).describe("The room is over at this time, whoever is in it.") }).strict().describe("A place in a room, given once to the one who takes it.")
export type DuelSeat = z.infer<typeof DuelSeatSchema>

export const DuelSeatSchemaId = "music-world.duel-seat.v1" as const;
