import { apiJson } from '@/lib/api-client';
import { DuelSeatSchema, type DuelSeat } from '@/templates/generated';

/** Makes a room; we are on the left and lead the talk. */
export const openRoom = async (): Promise<DuelSeat> => DuelSeatSchema.parse(await apiJson('/api/duels', { method: 'POST' }));
/** Takes the place that is left. */
export const joinRoom = async (room: string): Promise<DuelSeat> => DuelSeatSchema.parse(await apiJson(`/api/duels/${encodeURIComponent(room)}/seat`, { method: 'POST' }));
