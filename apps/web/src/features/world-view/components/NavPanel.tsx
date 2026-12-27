"use client";

import { useId, useState, type ReactElement, type ReactNode } from "react";
import { FOCUS_RING, Icon, IconButton } from "@/components/ui";
import { useT } from "@/i18n";
import { GLASS_PANEL } from "@/lib/glass";

/**
 * The one panel of the world dock (vehicles, or view and settings): under the buttons on a wide screen, a sheet above the player on a phone, so that the
 * world stays in view. The dock owns the button that opens it, and closes it with Escape or a press elsewhere.
 */
export function NavPanel({ id, title, onClose, children }: { id: string; title: string; onClose(): void; children: ReactNode }): ReactElement {
  const t = useT("world");
  return (
    <section
      aria-label={title}
      className={`pointer-events-auto absolute left-0 top-12 flex max-h-[calc(100dvh-var(--mw-dock-h,5rem)-4.75rem)] w-[23rem] max-w-full flex-col max-sm:fixed max-sm:inset-x-2 max-sm:bottom-[calc(var(--mw-dock-h,5rem)+0.5rem)] max-sm:top-auto max-sm:max-h-[46dvh] max-sm:w-auto ${GLASS_PANEL} text-sm text-[var(--mw-text)]`}
      id={id}
    >
      <header className="flex shrink-0 items-center justify-between gap-2 pl-4 pr-2 pt-2">
        <h2 className="text-sm font-semibold">{title}</h2>
        <IconButton label={t("nav.close")} onClick={onClose}>
          <Icon name="close" size={18} />
        </IconButton>
      </header>
      <div className="min-h-0 space-y-4 overflow-y-auto px-4 pb-4 pt-1">{children}</div>
    </section>
  );
}

/** A group of a panel, under its name. */
export function PanelSection({ title, icon, children }: { title: string; icon?: ReactNode; children: ReactNode }): ReactElement {
  const id = useId();
  return (
    <div aria-labelledby={id} role="group">
      <h3 className="mb-1.5 flex items-center gap-2 text-xs font-medium text-[var(--mw-text-muted)]" id={id}>
        {icon}
        {title}
      </h3>
      {children}
    </div>
  );
}

export const PANEL_ROW =
  `flex min-h-10 w-full items-center gap-2.5 rounded-[var(--mw-r-md)] px-3 py-1.5 text-left hover:bg-[var(--mw-surface-2)] disabled:opacity-50 disabled:hover:bg-transparent ${FOCUS_RING}`;

/** A switch of a panel. */
export function PanelSwitch({ on, label, onChange }: { on: boolean; label: string; onChange(on: boolean): void }): ReactElement {
  return (
    <button aria-checked={on} className={`${PANEL_ROW} justify-between`} onClick={() => onChange(!on)} role="switch" type="button">
      {label}
      <span aria-hidden="true" className={`relative h-5 w-9 shrink-0 rounded-full transition-colors duration-[var(--mw-dur-fast)] ${on ? "bg-[var(--mw-primary)]" : "bg-[var(--mw-border-strong)]"}`}>
        <span className={`absolute left-0.5 top-0.5 h-4 w-4 rounded-full bg-[var(--mw-text)] transition-transform duration-[var(--mw-dur-fast)] motion-reduce:transition-none ${on ? "translate-x-4" : ""}`} />
      </span>
    </button>
  );
}

/** A row of a panel that unfolds what belongs to it. */
export function PanelFold({ title, icon, disabled, onOpen, children }: { title: string; icon: ReactNode; disabled?: boolean; onOpen?(): void; children: ReactNode }): ReactElement {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <div>
      <button
        aria-controls={id}
        aria-expanded={open}
        className={PANEL_ROW}
        disabled={disabled}
        onClick={() => {
          if (!open) onOpen?.();
          setOpen(!open);
        }}
        type="button"
      >
        {icon}
        <span className="min-w-0 flex-1 truncate">{title}</span>
        <span className={`transition-transform duration-[var(--mw-dur-fast)] motion-reduce:transition-none ${open ? "rotate-180" : ""}`}>
          <Icon name="chevron" size={16} />
        </span>
      </button>
      {open && (
        <section aria-label={title} className="space-y-3 px-3 pb-2 pt-1" id={id}>
          {children}
        </section>
      )}
    </div>
  );
}
