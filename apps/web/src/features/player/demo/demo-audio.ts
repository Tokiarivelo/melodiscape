import { loadAudioUrl } from '../api/project.api';
import { synthesizeSong } from '../lib/synth-song';
import { DEMO_SONG } from './demo-song';

/** The demo song's audio; it must never break: if the MP3 cannot be loaded, the analysed notes are synthesized. */
export function loadDemoBuffer(): ReturnType<typeof loadAudioUrl> {
  return loadAudioUrl(DEMO_SONG.audioUrl).catch(() =>
    synthesizeSong(DEMO_SONG.analysis.notes, DEMO_SONG.analysis.durationSec),
  );
}
