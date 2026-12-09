import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { compileForgeTimeline } from '@/engine/forge/timeline';
import { StageBar } from './StageBar';

afterEach(cleanup);

const timeline = compileForgeTimeline({ durationSec: 120, beats: [], notes: [] });

describe('StageBar (req 3.1)', () => {
  it('shows every stage, marks the current one and seeks to a stage start', () => {
    const onSeek = vi.fn();
    render(<StageBar timeline={timeline} current={2} onSeek={onSeek} />);
    const buttons = screen.getAllByRole('button');
    expect(buttons).toHaveLength(7);
    expect(buttons[2]!.getAttribute('aria-current')).toBe('step');
    fireEvent.click(screen.getByRole('button', { name: 'Paint' }));
    expect(onSeek).toHaveBeenCalledWith(timeline.stages[4]!.start);
  });
});
