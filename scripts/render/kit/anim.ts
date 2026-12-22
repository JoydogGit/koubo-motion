import { interpolate, Easing } from "remotion";
import { EASE } from "./theme";

/**
 * Animation helpers.
 *
 * Everything routes through `interpolate` + `Easing.bezier`, per Remotion's
 * rules: CSS transitions and animations do not render, because each frame is
 * captured independently with no notion of "before".
 */

type Curve = readonly [number, number, number, number];

const bezier = (c: Curve) => Easing.bezier(c[0], c[1], c[2], c[3]);

/** 0 → 1 across a frame window, clamped at both ends. */
export const win = (
  frame: number,
  from: number,
  to: number,
  curve: Curve = EASE.enter,
) =>
  interpolate(frame, [from, to], [0, 1], {
    easing: bezier(curve),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

/** Maps a 0→1 progress onto any output range. */
export const at = (p: number, from: number, to: number) =>
  interpolate(p, [0, 1], [from, to]);

/**
 * Enter, hold, exit — for anything with a lifetime shorter than its scene.
 * Returns a single 0→1→0 value so opacity and transform stay in sync.
 */
export const life = (
  frame: number,
  start: number,
  duration: number,
  inFrames = 10,
  outFrames = 8,
) => {
  const end = start + duration;
  return interpolate(
    frame,
    [start, start + inFrames, end - outFrames, end],
    [0, 1, 1, 0],
    {
      easing: bezier(EASE.enter),
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    },
  );
};

/**
 * Staggered index delay. Items in a list must not appear together —
 * the eye needs a reading order, and that order is what makes a reveal
 * feel authored instead of dumped.
 */
export const stagger = (index: number, gap = 5) => index * gap;

/**
 * Continuous slow push-in. Uses the whole scene as its window so it never
 * restarts mid-shot, which is what makes a camera move read as intentional.
 */
export const pushIn = (
  frame: number,
  durationInFrames: number,
  amount = 0.06,
) =>
  interpolate(frame, [0, durationInFrames], [1, 1 + amount], {
    easing: bezier(EASE.editorial),
    extrapolateRight: "clamp",
  });

/** Deterministic pseudo-random, seeded by index. Never Math.random(). */
export const rnd = (i: number, salt = 0) => {
  const s = Math.sin(i * 12.9898 + salt * 78.233) * 43758.5453;
  return s - Math.floor(s);
};
