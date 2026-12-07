import { ObjectViewerPage } from '@/features/object-viewer';

export default async function ObjectsPage({
  searchParams,
}: {
  searchParams: Promise<{ model?: string | string[]; only?: string | string[] }>;
}) {
  const { model, only } = await searchParams;
  return (
    <ObjectViewerPage
      initialModel={typeof model === 'string' ? model : null}
      only={typeof only === 'string' && only ? only.split(',') : null}
    />
  );
}
