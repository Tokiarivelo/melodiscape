import { LIVING_CITY } from '@/templates/default';
import { TemplateSchema, type Template } from '@/templates/generated';
import living from './living-city.layout.json';

/**
 * The plan of the town of the demo, brought with the page (`<template id>:<plan>`, see `useDirectedLayout`): it opens at once and is built once, with or without a
 * server. Its seed was chosen among 400 cities by what one sees on arriving (towers, open street, no metro), then by eye.
 */
export const DEMO_LAYOUTS: Readonly<Record<string, NonNullable<Template['layout']>>> = {
  'living-city:ring': TemplateSchema.parse({ ...LIVING_CITY, layout: living }).layout!,
};
