import { ObjectViewerPage, safeBackHref } from '@/features/object-viewer';

export default async function ObjectsPage({
  searchParams,
}: {
  searchParams: Promise<{ model?: string | string[]; only?: string | string[]; from?: string | string[] }>;
}) {
  const { model, only, from } = await searchParams;
  return (
    <ObjectViewerPage
      backHref={safeBackHref(typeof from === 'string' ? from : null)}
      initialModel={typeof model === 'string' ? model : null}
      only={typeof only === 'string' && only ? only.split(',') : null}
    />
  );
}
