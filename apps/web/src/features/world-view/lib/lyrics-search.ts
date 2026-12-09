/** The "Search lyrics" action of a song without lyrics (provided by the page that owns the project). */
export interface LyricsSearch {
  /** A voice was detected in the song: only then is a search offered. */
  readonly voice: boolean;
  readonly status: "idle" | "searching" | "notFound" | "failed";
  /** Artist and title detected (tags, file name, lyrics) or typed earlier; null when unknown. */
  readonly track?: { readonly artist: string; readonly title: string } | null;
  /**
   * `query`: the artist and title typed by the listener, for a file without usable tags.
   * `refresh`: search again even when an earlier outcome is cached ("Re-analyse lyrics").
   */
  start(query?: { artist: string; title: string }, refresh?: boolean): void;
}
