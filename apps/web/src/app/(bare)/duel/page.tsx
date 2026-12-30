import { DuelPage } from '@/features/duel';
import { parseGrade } from '@/xr/fight/fight-quality';

export default async function DuelRoute({ searchParams }: { searchParams: Promise<{ grade?: string | string[]; at?: string | string[]; show?: string | string[] }> }) {
  const { grade, at, show } = await searchParams;
  const second = typeof at === 'string' && at !== '' ? Number(at) : NaN;
  return <DuelPage at={Number.isFinite(second) ? second : null} grade={parseGrade(typeof grade === 'string' ? grade : null)} show={show === '1'} />;
}
