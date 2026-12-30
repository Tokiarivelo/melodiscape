import { TemplateSchema, type Template } from '@/templates/generated';
import plateJson from './test-plate.json';

/**
 * Tests only: a small world on a plate, light to build. It was the world of the demo until 2026-12-29 (`neon-nocturne`); it is no longer offered anywhere, but copies that
 * people saved from it still carry its rules, so the engine goes on knowing it (`PLATE_TEMPLATE_ID`).
 */
export const NEON_NOCTURNE: Template = TemplateSchema.parse(plateJson);
