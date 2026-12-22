import React from "react";
import { useCurrentFrame, interpolate, Easing } from "remotion";
import { useScale } from "./scale";
import { COLOR, FONT, TYPE, SAFE, EASE } from "./theme";

const ez = (c: readonly [number, number, number, number]) =>
  Easing.bezier(c[0], c[1], c[2], c[3]);

/**
 * Motion graphics that serve the words.
 *
 * Every element here exists because a specific line of the script needs it —
 * a claim needs weight, a number needs to land, a code needs to be copied.
 * None of it is abstract decoration, which is what separates a real edit
 * from shapes moving on a screen.
 */

/* ------------------------------------------------------------------ *
 * StatementTakeover — the video dims and one claim owns the frame.
 * Reserved for the single strongest line. Overused, it stops working.
 * ------------------------------------------------------------------ */
export const StatementTakeover: React.FC<{
  text: string;
  durationInFrames: number;
  /** the one word that carries the claim */
  highlight?: string;
}> = ({ text, durationInFrames, highlight }) => {
  const k = useScale();
  const frame = useCurrentFrame();

  const inP = interpolate(frame, [0, 9], [0, 1], {
    easing: ez(EASE.snap),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const outP = interpolate(
    frame,
    [durationInFrames - 8, durationInFrames],
    [1, 0],
    { easing: ez(EASE.snap), extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );
  const alive = Math.min(inP, outP);

  // a slow drift keeps the hold from feeling like a freeze frame
  const drift = interpolate(frame, [0, durationInFrames], [0, -18], {
    easing: ez(EASE.editorial),
    extrapolateRight: "clamp",
  });

  const words = text.split(" ");
  const hi = highlight?.toLowerCase();

  return (
    <>
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: `linear-gradient(180deg, rgba(10,10,10,0.86), rgba(10,10,10,0.94))`,
          opacity: alive,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: SAFE.x * k,
          right: SAFE.x * k,
          top: "50%",
          transform: `translateY(calc(-50% + ${drift}px))`,
          textAlign: "center",
          opacity: alive,
        }}
      >
        {words.map((w, i) => {
          // words land one after another, not all at once
          const p = interpolate(frame, [4 + i * 4, 16 + i * 4], [0, 1], {
            easing: ez(EASE.enter),
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          const isHi = hi && w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "") === hi;
          return (
            <span
              key={i}
              style={{
                display: "inline-block",
                marginRight: "0.26em",
                fontFamily: FONT.display,
                fontWeight: 900,
                fontSize: TYPE.title * k,
                lineHeight: 1.02,
                letterSpacing: "-0.035em",
                textTransform: "uppercase",
                color: isHi ? COLOR.fire : COLOR.cream,
                opacity: p,
                transform: `translateY(${(1 - p) * 40}px)`,
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
    </>
  );
};

/* ------------------------------------------------------------------ *
 * StatCounter — a number that counts up as it is spoken.
 * A static number is read; a counting number is watched.
 * ------------------------------------------------------------------ */
export const StatCounter: React.FC<{
  value: number;
  startValue?: number;
  displayValue?: number;
  label: string;
  /** goes in front of the number — currency, mostly */
  prefix?: string;
  suffix?: string;
  decimals?: number;
  durationInFrames: number;
  /** vertical placement — on a talking head this must clear the eyes */
  top?: number;
}> = ({ value, startValue = 0, displayValue, label, prefix = "", suffix = "", decimals = 0, durationInFrames, top = 640 }) => {
  const k = useScale();
  const frame = useCurrentFrame();

  const countP = interpolate(frame, [2, Math.min(34, durationInFrames - 10)], [0, 1], {
    easing: ez(EASE.enter),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const alive = interpolate(
    frame,
    [0, 7, durationInFrames - 7, durationInFrames],
    [0, 1, 1, 0],
    { easing: ez(EASE.enter), extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );
  // the number settles with a small scale release
  const settle = interpolate(frame, [2, 30], [1.16, 1], {
    easing: ez(EASE.enter),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const shown = (displayValue ?? (startValue+(value-startValue)*countP)).toFixed(decimals).replace(".", ",");

  // the panel wipes open before the number lands, so the number never has to
  // fight the footage for contrast — this is what makes it read on any clip
  const wipe = interpolate(frame, [0, 12], [0, 1], {
    easing: ez(EASE.snap),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div className="stat"
      style={{
        position: "absolute",
        left: SAFE.x * k,
        right: SAFE.x * k,
        top,
        opacity: alive,
      }}
    >
      <div
        style={{
          background: "rgba(10,10,10,0.9)",
          borderLeft: `${8 * k}px solid ${COLOR.fire}`,
          padding: `${26 * k}px ${32 * k}px`,
          transformOrigin: "left center",
          transform: `scaleX(${wipe})`,
          boxShadow: "0 24px 70px rgba(0,0,0,0.6)",
        }}
      >
        <div
          style={{
            fontFamily: FONT.display,
            fontWeight: 900,
            fontSize: TYPE.hero * k,
            lineHeight: 0.9,
            letterSpacing: "-0.05em",
            color: COLOR.fire,
            transform: `scale(${settle})`,
            transformOrigin: "left center",
            opacity: wipe > 0.9 ? 1 : 0,
          }}
        >
          {prefix}
          {shown}
          {suffix}
        </div>
        <div
          style={{
            marginTop: 10,
            fontFamily: FONT.mono,
            fontWeight: 700,
            fontSize: TYPE.label * k,
            letterSpacing: "0.2em",
            textTransform: "uppercase",
            color: COLOR.cream,
            opacity: interpolate(frame, [14, 26], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }),
          }}
        >
          {label}
        </div>
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ *
 * CodeCard — a promo code the viewer is meant to remember and type.
 * Built to look copyable: mono type, a bordered field, a lock-in snap.
 * ------------------------------------------------------------------ */
export const CodeCard: React.FC<{
  code: string;
  caption: string;
  durationInFrames: number;
}> = ({ code, caption, durationInFrames }) => {
  const k = useScale();
  const frame = useCurrentFrame();

  const alive = interpolate(
    frame,
    [0, 8, durationInFrames - 8, durationInFrames],
    [0, 1, 1, 0],
    { easing: ez(EASE.enter), extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );
  const rise = interpolate(frame, [0, 14], [46, 0], {
    easing: ez(EASE.enter),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  // characters type in, so the eye follows the code as it forms
  const chars = Math.round(
    interpolate(frame, [8, 8 + code.length * 2], [0, code.length], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }),
  );
  // border locks in after the code finishes typing
  const lock = interpolate(
    frame,
    [8 + code.length * 2, 14 + code.length * 2],
    [0, 1],
    { easing: ez(EASE.snap), extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );

  return (
    <div
      style={{
        position: "absolute",
        left: SAFE.x * k,
        right: SAFE.x * k,
        top: 620,
        opacity: alive,
        transform: `translateY(${rise}px)`,
        textAlign: "center",
      }}
    >
      <div
        style={{
          fontFamily: FONT.mono,
          fontWeight: 700,
          fontSize: TYPE.micro * k,
          letterSpacing: "0.22em",
          textTransform: "uppercase",
          color: COLOR.creamDim,
          marginBottom: 16,
        }}
      >
        {caption}
      </div>
      <div
        style={{
          display: "inline-block",
          padding: `${22 * k}px ${40 * k}px`,
          background: "rgba(10,10,10,0.82)",
          border: `3px solid ${
            lock > 0.5 ? COLOR.fire : "rgba(242,242,242,0.28)"
          }`,
          boxShadow:
            lock > 0.5 ? `0 0 44px rgba(255,68,35,${0.34 * lock})` : "none",
        }}
      >
        <span
          style={{
            fontFamily: FONT.mono,
            fontWeight: 700,
            fontSize: TYPE.lead * k,
            letterSpacing: "0.06em",
            color: COLOR.cream,
          }}
        >
          {code.slice(0, chars)}
        </span>
        {chars < code.length ? (
          <span
            style={{
              display: "inline-block",
              width: 4,
              height: TYPE.lead * k * 0.82 * k,
              marginLeft: 6,
              background: COLOR.fire,
              verticalAlign: "-8px",
              // blink is driven by the frame, never a CSS animation
              opacity: Math.floor(frame / 7) % 2 === 0 ? 1 : 0,
            }}
          />
        ) : null}
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ *
 * Chip — a short label that punches in beside a spoken phrase.
 * ------------------------------------------------------------------ */
export const Chip: React.FC<{
  text: string;
  durationInFrames: number;
  top?: number;
}> = ({ text, durationInFrames, top = 470 }) => {
  const k = useScale();
  const frame = useCurrentFrame();
  const alive = interpolate(
    frame,
    [0, 6, durationInFrames - 6, durationInFrames],
    [0, 1, 1, 0],
    { easing: ez(EASE.snap), extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );
  const pop = interpolate(frame, [0, 10], [0.8, 1], {
    easing: ez(EASE.enter),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const tilt = interpolate(frame, [0, durationInFrames], [-2.5, -1.2], {
    easing: ez(EASE.editorial),
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        top,
        display: "flex",
        justifyContent: "center",
        opacity: alive,
      }}
    >
      <div
        style={{
          background: COLOR.fire,
          color: "#fff",
          fontFamily: FONT.display,
          fontWeight: 900,
          fontSize: TYPE.body * k,
          letterSpacing: "-0.01em",
          textTransform: "uppercase",
          padding: `${14 * k}px ${30 * k}px`,
          transform: `scale(${pop}) rotate(${tilt}deg)`,
          boxShadow: "0 18px 50px rgba(255,68,35,0.4)",
        }}
      >
        {text}
      </div>
    </div>
  );
};
