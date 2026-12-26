import { isPlanId } from '@/engine/base-plan';
import { parseMake } from '@/features/making';
import { ProjectPlayback } from '@/features/player';

interface ProjectPlayPageProps {
  params: Promise<{ projectId: string }>;
  searchParams: Promise<{ template?: string | string[]; plan?: string | string[]; make?: string | string[] }>;
}

export default async function ProjectPlayPage({ params, searchParams }: ProjectPlayPageProps) {
  const [{ projectId }, { template, plan, make }] = await Promise.all([params, searchParams]);
  return (
    <main className="h-dvh w-full">
      <ProjectPlayback projectId={projectId} storeTemplateId={typeof template === 'string' ? template : null} planId={typeof plan === 'string' && isPlanId(plan) ? plan : null} initialMake={parseMake(make)} />
    </main>
  );
}
