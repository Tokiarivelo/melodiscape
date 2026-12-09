import {
  DirectorProvidersSchema,
  DirectorResultSchema,
  LayoutResultSchema,
  type DirectorProviders,
  type DirectorResult,
  type LayoutResult,
  type Template,
} from '@/templates/generated';
import { apiJson } from '@/lib/api-client';
import type { DirectorSource, ProviderId } from '../interfaces/director.interfaces';

/** `GET /api/director/providers`, validated with `music-world.director-providers.v1`. */
export async function getDirectorProviders(): Promise<DirectorProviders> {
  return DirectorProvidersSchema.parse(await apiJson('/api/director/providers', { cache: 'no-store' }));
}

/** Generates a world template; the result (template included) is validated with `music-world.director-result.v1`. */
export async function generateWorld(source: DirectorSource, provider: ProviderId): Promise<DirectorResult> {
  const url =
    source.kind === 'project' ? `/api/projects/${encodeURIComponent(source.projectId)}/director` : '/api/director/demo';
  const body = source.kind === 'project' ? { provider } : { provider, analysis: source.analysis };
  const init = { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) };
  return DirectorResultSchema.parse(await apiJson(url, init));
}

export interface LayoutOptions {
  readonly provider?: ProviderId;
  /** Base plan of a town or a city; null: the template's own. */
  readonly plan?: string | null;
  /** Ask for a new layout instead of the stored one. */
  readonly regenerate?: boolean;
}

/**
 * Where each object of the chosen template and base plan stands (a project's song, or the shipped demo song): the stored
 * layout of that combination, or one the director writes and stores.
 */
export async function directLayout(source: DirectorSource, template: Template, options: LayoutOptions = {}): Promise<LayoutResult> {
  const url =
    source.kind === 'project' ? `/api/projects/${encodeURIComponent(source.projectId)}/layout` : '/api/director/layout/demo';
  const { provider, plan, regenerate } = options;
  const body = {
    template,
    ...(provider ? { provider } : {}),
    ...(plan ? { plan } : {}),
    ...(regenerate ? { regenerate: true } : {}),
    ...(source.kind === 'demo' ? { analysis: source.analysis } : {}),
  };
  const init = { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) };
  return LayoutResultSchema.parse(await apiJson(url, init));
}

/** `PUT /api/projects/{id}/layout`: the owner's edited layout of a template and base plan, kept until a regenerate. */
export async function saveLayout(projectId: string, template: Template, plan: string | null, layout: NonNullable<Template['layout']>): Promise<LayoutResult> {
  const init = { method: 'PUT', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ template, plan, layout }) };
  return LayoutResultSchema.parse(await apiJson(`/api/projects/${encodeURIComponent(projectId)}/layout`, init));
}
