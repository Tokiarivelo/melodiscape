import type { ReactElement } from "react";

interface IconProps {
  className?: string;
}

const base = {
  "aria-hidden": true,
  fill: "none",
  height: 16,
  stroke: "currentColor",
  strokeLinecap: "round",
  strokeLinejoin: "round",
  strokeWidth: 2,
  viewBox: "0 0 24 24",
  width: 16,
} as const;

/** Street-View style little person (also used as the draggable pegman). */
export function PegmanIcon({ className }: IconProps): ReactElement {
  return (
    <svg {...base} className={className} fill="currentColor" stroke="none">
      <circle cx="12" cy="4.5" r="2.5" />
      <path d="M9 8h6a1.5 1.5 0 0 1 1.5 1.5V14H15v8h-2.2v-5.5h-1.6V22H9v-8H7.5V9.5A1.5 1.5 0 0 1 9 8Z" />
    </svg>
  );
}

/** A train seen from the front (the Ride button). */
export function TrainIcon({ className }: IconProps): ReactElement {
  return (
    <svg {...base} className={className}>
      <rect height="13" rx="3" width="12" x="6" y="3" />
      <path d="M6 11h12M9 20l-2 2M15 20l2 2" />
      <circle cx="9.5" cy="15" r="0.8" fill="currentColor" />
      <circle cx="14.5" cy="15" r="0.8" fill="currentColor" />
    </svg>
  );
}

export function ExploreIcon({ className }: IconProps): ReactElement {
  return (
    <svg {...base} className={className}>
      <circle cx="12" cy="12" r="9" />
      <path d="m15.5 8.5-2 5-5 2 2-5 5-2Z" />
    </svg>
  );
}

export function ResetIcon({ className }: IconProps): ReactElement {
  return (
    <svg {...base} className={className}>
      <path d="M3 12a9 9 0 1 0 3-6.7" />
      <path d="M3 4v5h5" />
    </svg>
  );
}

/** A hot-air balloon (balloons and airships). */
export function BalloonIcon({ className }: IconProps): ReactElement {
  return (
    <svg {...base} className={className}>
      <path d="M12 2.5a7 7 0 0 0-7 7c0 3.6 3.2 5.6 4.8 8h4.4c1.6-2.4 4.8-4.4 4.8-8a7 7 0 0 0-7-7ZM10 21.5h4M10 17.5v4M14 17.5v4M12 2.5c-2 2-2.6 4.3-2.6 7s.6 5.3 1.3 8M12 2.5c2 2 2.6 4.3 2.6 7s-.6 5.3-1.3 8" />
    </svg>
  );
}

export function WheelIcon({ className }: IconProps): ReactElement {
  return (
    <svg {...base} className={className}>
      <path d="M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M12 10a2 2 0 1 0 0 4a2 2 0 1 0 0-4M3.3 10.5l6.8.9M20.7 10.5l-6.8.9M12 14v7" />
    </svg>
  );
}

export function DoorIcon({ className }: IconProps): ReactElement {
  return (
    <svg {...base} className={className}>
      <path d="M5 21V4l9-1.5v19zM14 5h5v16h-5M11 12v1M3 21h18" />
    </svg>
  );
}

export function CameraIcon({ className }: IconProps): ReactElement {
  return (
    <svg {...base} className={className}>
      <path d="M3 8h11v9H3zM14 11.5l6-3v8l-6-3M6 8l1-2h3l1 2" />
    </svg>
  );
}

export function UpIcon({ className }: IconProps): ReactElement {
  return (
    <svg {...base} className={className}>
      <path d="M12 20V5M5.5 11.5L12 5l6.5 6.5" />
    </svg>
  );
}

export function DownIcon({ className }: IconProps): ReactElement {
  return (
    <svg {...base} className={className}>
      <path d="M12 4v15M5.5 12.5L12 19l6.5-6.5" />
    </svg>
  );
}
