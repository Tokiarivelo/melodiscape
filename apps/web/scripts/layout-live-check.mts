/**
 * Live check of the stored AI layouts (spec 17, task 1.9) against a running API: every store template, two base plans
 * for a town or a city, two calls each (the second must be read back from the store, with the same seed).
 *
 *   npx tsx --tsconfig tsconfig.json scripts/layout-live-check.mts <projectId> [apiBase]
 *
 * Each first call may ask the model (Muse, ~20 s) and spend; the second costs nothing.
 */
import { withPlan, type PlanId } from '@/engine/base-plan';
import { worldPlanKind } from '@/engine/world-plan';

const [projectId, api = 'http://localhost:8000'] = process.argv.slice(2);
if (!projectId) throw new Error('usage: layout-live-check.mts <projectId> [apiBase]');

interface Step {
  kind: string;
  patch: string | null;
  weight: number;
  district: string | null;
}

const describe = (steps: Step[]): string =>
  steps.map((s) => `${s.kind.replace('recipe:', '')}${s.district ? `@${s.district}` : ''}${s.patch ? `@${s.patch}` : ''}×${s.weight}`).join(' ');

const page = (await (await fetch(`${api}/api/templates?limit=50`)).json()) as { items: { template: Parameters<typeof worldPlanKind>[0] }[] };
let failures = 0;
for (const { template: base } of page.items) {
  const kind = worldPlanKind(base);
  if (!['reef', 'realm', 'city'].includes(kind)) {
    console.log(`${base.name} [${kind}] no layout`);
    continue;
  }
  const plans: (PlanId | null)[] = kind === 'city' ? ['ring', 'citadel'] : [null];
  for (const plan of plans) {
    const template = plan ? withPlan(base as never, plan) : base;
    const seen: { seed: number; stored: boolean; provider: string }[] = [];
    for (const run of [1, 2]) {
      const started = Date.now();
      const response = await fetch(`${api}/api/projects/${projectId}/layout`, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ template, plan }),
      });
      const body = (await response.json()) as { layout: { seed: number; patches: unknown[]; sequence: Step[] }; provider: string; stored: boolean; fallbacks: { reason: string }[] };
      if (response.status !== 200) {
        console.log(`${base.name} plan=${plan ?? '-'} HTTP ${response.status} ${JSON.stringify(body).slice(0, 160)}`);
        failures += 1;
        break;
      }
      seen.push({ seed: body.layout.seed, stored: body.stored, provider: body.provider });
      const skipped = body.fallbacks.map((f) => f.reason).join(',') || '-';
      console.log(`${base.name} [${kind}] plan=${plan ?? '-'} run${run} ${Date.now() - started} ms ${body.provider} stored=${body.stored} seed=${body.layout.seed} patches=${body.layout.patches.length} skipped=${skipped}`);
      if (run === 1) console.log(`    ${describe(body.layout.sequence).slice(0, 320)}`);
    }
    // A mock answer (model timed out) is asked again on the next call: then the second call is new, same seed.
    const retried = seen[0]?.provider === 'mock' && seen[1]?.provider !== 'mock';
    if (seen.length === 2 && ((!seen[1]!.stored && !retried) || seen[0]!.seed !== seen[1]!.seed)) {
      console.log(`    FAIL: the second call was not read back with the same seed`);
      failures += 1;
    }
  }
}
console.log(failures === 0 ? 'OK' : `${failures} failure(s)`);
process.exitCode = failures === 0 ? 0 : 1;
