import type { Template } from '@/templates/generated';
import { NEON_NOCTURNE } from './test-plate';

/**
 * Tests only: the test plate's rules under another id, so it is a literal city (`templateIsCity`). The
 * plate itself is not one (its buildings stand in its zones, as in the reference image).
 */
export const TEST_CITY: Template = { ...(NEON_NOCTURNE as Template), id: 'neon-test-city' };
