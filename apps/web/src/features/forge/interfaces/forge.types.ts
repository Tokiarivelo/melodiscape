import type { ForgeField } from '@/engine/forge/field';

export type ForgeLoad =
  | { readonly status: 'loading' }
  | { readonly status: 'ready'; readonly field: ForgeField }
  | { readonly status: 'error' };
