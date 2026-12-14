// GENERATED — do not edit. Source: apps/api/music_world/schemas (run `make schemas`).

import { z } from "zod"

export const ChibiGallerySchema = z.object({ "generations": z.array(z.object({ "id": z.string(), "number": z.number().int().gte(1), "title": z.string().max(120), "date": z.string().max(40).describe("As written in the generation log, e.g. 2026-12-14."), "method": z.string().max(120), "rights": z.string().max(200).describe("Licence or privacy note; render as text."), "summary": z.string().max(1200).default(""), "filesAvailable": z.boolean().describe("False when the generation's files are not on this server."), "versions": z.array(z.object({ "id": z.string(), "label": z.string().max(80), "note": z.string().max(600).default(""), "modelUrl": z.union([z.string(), z.null()]).describe("GLB of this version; null when only images were kept."), "yaw": z.number().int().gte(-180).lte(180).describe("Turn (degrees about the up axis) that puts the face in front.").default(0), "images": z.array(z.object({ "url": z.string().describe("Served by `GET /api/admin/chibi/{generation}/{version}/{file}` (moderators only)."), "caption": z.string().max(120) }).strict()), "metrics": z.array(z.object({ "label": z.string().max(80), "value": z.string().max(80) }).strict()) }).strict()) }).strict()) }).strict().describe("Every generation, oldest first.")
export type ChibiGallery = z.infer<typeof ChibiGallerySchema>

export const ChibiGallerySchemaId = "music-world.chibi-gallery.v1" as const;
