import { ChibiGallerySchema, type ChibiGallery } from '@/templates/generated';
import { apiJson } from '@/lib/api-client';
import { CHIBI_API } from '../consts/chibi-gallery.consts';

export type Generation = ChibiGallery['generations'][number];
export type GenerationVersion = Generation['versions'][number];

export interface ChibiGalleryApi {
  load(): Promise<ChibiGallery>;
}

/** `GET /api/admin/chibi` (moderators only: 404 for everyone else). */
export const chibiGalleryApi: ChibiGalleryApi = {
  async load() {
    return ChibiGallerySchema.parse(await apiJson(CHIBI_API, { cache: 'no-store' }));
  },
};
