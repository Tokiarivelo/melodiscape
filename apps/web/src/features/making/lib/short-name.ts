/** "Ondin, the lighthouse keeper" is Ondin on a card. */
export const shortName = ({ title }: { title: string }): string => title.split(',')[0]!.trim();
