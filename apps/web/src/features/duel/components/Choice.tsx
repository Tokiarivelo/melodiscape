'use client';

import { Segmented, type SegmentedOption } from '@/components/ui';

interface ChoiceProps<V extends string> {
  readonly label: string;
  readonly value: V;
  readonly options: readonly SegmentedOption<V>[];
  readonly onChange: (value: V) => void;
}

/** A named choice of the menu; its buttons are as high as a thumb needs. */
export function Choice<V extends string>({ label, ...rest }: ChoiceProps<V>) {
  return (
    <div className="flex flex-col gap-1.5">
      <p aria-hidden className="text-xs text-[var(--mw-text-muted)]">
        {label}
      </p>
      <div className="max-w-full overflow-x-auto [&_button]:h-11 [&_button]:shrink-0 [&_button]:whitespace-nowrap sm:[&_button]:h-9">
        <Segmented label={label} {...rest} />
      </div>
    </div>
  );
}
