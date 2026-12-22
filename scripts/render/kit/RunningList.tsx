import React from "react";
import { useCurrentFrame, useVideoConfig, interpolate, Easing } from "remotion";
import { useScale } from "./scale";
import { COLOR, FONT, TYPE, SAFE, EASE } from "./theme";

const ez = (c: readonly [number, number, number, number]) =>
  Easing.bezier(c[0], c[1], c[2], c[3]);

/**
 * RunningList — a list that persists while the speaker works through it.
 *
 * Some scripts name three things over fifteen seconds. Cutting away to a
 * graphic for each one loses the thread; showing all three up front spoils
 * the reveal. So the list stays on screen and fills in as each item is
 * actually spoken, with the current one lit.
 *
 * Timings are absolute seconds from the start of the composition, because
 * the items are pinned to when the words are said, not to the list's own
 * lifetime.
 */
export const RunningList: React.FC<{
  title?: string;
  items: { label: string; note?: string; atSec: number }[];
  /** absolute second the list appears */
  fromSec: number;
  durationInFrames: number;
  top?: number;
}> = ({ title, items, fromSec, durationInFrames, top = 250 }) => {
  const k = useScale();
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const absSec = fromSec + frame / fps;

  const alive = interpolate(
    frame,
    [0, 9, durationInFrames - 5, durationInFrames],
    [0, 1, 1, 0],
    { easing: ez(EASE.enter), extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );

  // the item most recently spoken is the live one
  let activeIdx = -1;
  items.forEach((it, i) => {
    if (absSec >= it.atSec) activeIdx = i;
  });

  return (
    <div
      style={{
        position: "absolute",
        left: SAFE.x * k,
        right: SAFE.x * k,
        top,
        opacity: alive,
      }}
    >
      {title ? (
        <div
          style={{
            fontFamily: FONT.mono,
            fontWeight: 700,
            fontSize: TYPE.micro * k,
            letterSpacing: "0.22em",
            textTransform: "uppercase",
            color: COLOR.fire,
            marginBottom: 20 * k,
            textShadow: "0 2px 14px rgba(0,0,0,0.9)",
          }}
        >
          {title}
        </div>
      ) : null}

      {items.map((it, i) => {
        const startFrame = (it.atSec - fromSec) * fps;
        const p = interpolate(frame, [startFrame, startFrame + 8], [0, 1], {
          easing: ez(EASE.enter),
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
        if (p <= 0.001) return null;

        const isActive = i === activeIdx;
        // a brief pulse as it lands, so the arrival is felt
        const land = interpolate(
          frame,
          [startFrame, startFrame + 8, startFrame + 20],
          [0, 1, 0],
          { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
        );

        return (
          <div
            key={i} className={isActive?"bubble hot":"bubble"}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 16 * k,
              marginBottom: 12 * k,
              padding: `${16 * k}px ${20 * k}px`,
              background: isActive ? "rgba(255,68,35,0.14)" : "rgba(10,10,10,0.82)",
              borderLeft: `${6 * k}px solid ${isActive ? COLOR.fire : "rgba(242,242,242,0.26)"}`,
              opacity: p * (isActive ? 1 : 0.92),
              transform: `translateY(${(1-p)*35}px) scale(${.86+.14*p+land*.048})`,
              boxShadow: isActive
                ? `0 0 ${30 * (0.5 + land * 0.5)}px rgba(255,68,35,0.3)`
                : "none",
            }}
          >
            <div
              style={{
                fontFamily: FONT.mono,
                fontWeight: 700,
                fontSize: TYPE.label * k,
                color: isActive ? COLOR.fire : COLOR.creamDim,
                flex: "none",
              }}
            >
              {String(i + 1).padStart(2, "0")}
            </div>
            <div>
              <div
                style={{
                  fontFamily: FONT.display,
                  fontWeight: 900,
                  fontSize: TYPE.body * k * 0.82 * k,
                  textTransform: "uppercase",
                  letterSpacing: "-0.02em",
                  lineHeight: 1.04,
                  color: COLOR.cream,
                }}
              >
                {it.label}
              </div>
              {it.note ? (
                <div
                  style={{
                    marginTop: 4 * k,
                    fontFamily: FONT.body,
                    fontSize: TYPE.micro * k * 1.02 * k,
                    color: COLOR.creamDim,
                    lineHeight: 1.3,
                  }}
                >
                  {it.note}
                </div>
              ) : null}
            </div>
          </div>
        );
      })}
    </div>
  );
};
