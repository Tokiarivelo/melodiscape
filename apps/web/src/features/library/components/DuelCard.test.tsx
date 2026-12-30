import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';
import { DUEL_ROUTE } from '@/features/duel/consts/duel.consts';
import { ROOM_ROUTE } from '@/features/duel/consts/room.consts';
import { DuelCard } from './DuelCard';

it('leads to the duel and to the duel on line', () => {
  render(<DuelCard />);
  expect(screen.getByRole('link', { name: 'Fight' }).getAttribute('href')).toBe(DUEL_ROUTE);
  expect(screen.getByRole('link', { name: 'Play online' }).getAttribute('href')).toBe(ROOM_ROUTE);
});
