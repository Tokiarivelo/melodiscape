import { loadDemoBuffer, loadProjectAudio } from '@/features/player';

/** Heard under a fight: `demo`, `none`, or the id of a song. One that cannot be loaded is a fight without a song. */
export async function songOf(music: string): Promise<AudioBuffer | null> {
  try {
    return music === 'none' ? null : await (music === 'demo' ? loadDemoBuffer() : loadProjectAudio(music));
  } catch {
    return null;
  }
}
