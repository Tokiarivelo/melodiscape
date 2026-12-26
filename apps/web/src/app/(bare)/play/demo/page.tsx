import { isPlanId } from '@/engine/base-plan';
import { parseMake } from '@/features/making';
import { DemoPlayback } from '@/features/player';

export default async function DemoPlayPage({
  searchParams,
}: {
  searchParams: Promise<{ template?: string | string[]; plan?: string | string[]; make?: string | string[] }>;
}) {
  const { template, plan, make } = await searchParams;
  return (
    <main className="h-dvh w-full">
      <DemoPlayback storeTemplateId={typeof template === 'string' ? template : null} planId={typeof plan === 'string' && isPlanId(plan) ? plan : null} initialMake={parseMake(make)} />
    </main>
  );
}
