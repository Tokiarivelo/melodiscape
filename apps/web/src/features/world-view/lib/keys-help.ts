/** A help line without what one key does (its parts stand between " · "), when that key does nothing here. */
export function withoutKey(help: string, key: string): string {
  return help.split(" · ").filter((part) => !part.startsWith(`${key} `)).join(" · ");
}
