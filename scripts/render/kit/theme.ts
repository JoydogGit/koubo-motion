/**
 * NULLFRAME KIT — design contract.
 *
 * Every value a template is allowed to use lives here. Templates never
 * hardcode a color, a size or a duration: they read from this file.
 *
 * That is the whole reason renders stay on-brand across hundreds of videos
 * instead of drifting — and the reason an AI agent filling in content
 * cannot accidentally invent a new look.
 */

export const COLOR = {
  ink: "#0A0A0A",          // background
  inkSoft: "#141414",      // raised surfaces
  cream: "#F2F2F2",        // primary text
  creamDim: "#B9B4B2",     // secondary text
  fire: "#FF4423",         // the single accent — used sparingly
  fireSoft: "#FF8A72",
  ok: "#22C55E",           // only for explicit yes/no beats
  no: "#EF4444",
} as const;

/**
 * Type scale. Vertical video is read at arm's length on a phone, so the
 * usable range is much narrower than on web — anything under ~34px is
 * unreadable at a glance and anything over ~150px wraps badly.
 */
/**
 * Type scale, expressed against a 1080-wide reference frame.
 *
 * These were originally absolute pixels tuned on a 720-wide clip, which
 * made every value proportionally wrong the moment a 1080 clip arrived —
 * text came out small and words collided. Everything now scales with the
 * real frame width via `useScale()`.
 */
export const TYPE = {
  hero: 198,
  title: 129,
  lead: 87,
  body: 66,
  caption: 78,
  label: 42,
  micro: 33,
} as const;

/** Reference width the scale above is written against. */
export const REF_W = 1080;

export const FONT = {
  display: '"Inter Tight", system-ui, sans-serif',
  body: '"Inter", system-ui, sans-serif',
  mono: '"JetBrains Mono", ui-monospace, monospace',
} as const;

/** Safe area. Platform UI covers the edges of a 1080x1920 frame. */
export const SAFE = {
  x: 84,
  top: 220,     // clears the platform header
  bottom: 380,  // clears caption zone + platform controls
} as const;

/**
 * Motion vocabulary — three curves, and only three. Every animation in
 * every template uses one of these. This is what makes separate scenes
 * feel like one system instead of a pile of effects.
 */
export const EASE = {
  /** enters and settles, no overshoot — the default for anything appearing */
  enter: [0.16, 1, 0.3, 1] as const,
  /** symmetric, for slow editorial moves like a push-in */
  editorial: [0.45, 0, 0.55, 1] as const,
  /** sharp, for hard state changes: a snap, a cut, a lock */
  snap: [0.7, 0, 0.2, 1] as const,
};

/** Beat lengths in frames at 30fps. Named so timing reads as intent. */
export const BEAT = {
  instant: 4,
  fast: 8,
  base: 14,
  slow: 22,
  hold: 45,
} as const;
