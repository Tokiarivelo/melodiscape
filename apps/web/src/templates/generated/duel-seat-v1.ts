// GENERATED — do not edit. Source: apps/api/music_world/schemas (run `make schemas`).

import { z } from "zod"

export const DuelSeatSchema = z.object({ "room": z.string().max(32).describe("What the link carries."), "side": z.number().int().gte(0).lte(1).describe("0 made the room and makes the offers, 1 came by link."), "token": z.string().max(64).describe("Proves the place, also when coming back; never in an address."), "iceUrls": z.array(z.string()).max(8).describe("Servers that tell a device its public address; empty: same network only."), "closesAt": z.string().datetime({ offset: true }).describe("The room is over at this time, whoever is in it.") }).strict().describe("A place in a room, given once to the one who takes it.")
export type DuelSeat = z.infer<typeof DuelSeatSchema>

export const DuelSeatSchemaId = "music-world.duel-seat.v1" as const;
