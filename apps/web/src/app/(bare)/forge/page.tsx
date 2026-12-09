import { ForgePage } from '@/features/forge';

export default async function Forge({
  searchParams,
}: {
  searchParams: Promise<{ quality?: string | string[]; object?: string | string[] }>;
}) {
  const { quality, object } = await searchParams;
  return (
    <ForgePage
      quality={typeof quality === 'string' ? quality : null}
      object={typeof object === 'string' ? object : null}
    />
  );
}
