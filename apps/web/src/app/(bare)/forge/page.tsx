import { ForgePage } from '@/features/forge';

export default async function Forge({ searchParams }: { searchParams: Promise<{ quality?: string | string[] }> }) {
  const { quality } = await searchParams;
  return <ForgePage quality={typeof quality === 'string' ? quality : null} />;
}
