import { TemplateSchema, type Template } from '@/templates/generated';
import livingCityJson from './living-city.json';

/** The world of the demo and of every song whose world was not chosen: the Living City of the store (the same file, kept equal by `living-city.test.ts`), validated like any other template. */
export const LIVING_CITY: Template = TemplateSchema.parse(livingCityJson);
export const DEFAULT_TEMPLATE = LIVING_CITY;
/** Templates that need no server; the template store (`06-template-store`) brings the others. */
export const BUILTIN_TEMPLATES: readonly Template[] = [LIVING_CITY];
