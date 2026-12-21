import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, StageShell } from "../theme";

export interface SplitColumn {
  badge: string;
  title: string;
  accent?: "blue" | "ok" | "warn" | "bad";
  items: string[];
}

export interface ComparisonSplitProps {
  durationSec: number;
  pill: string;
  title: string;
  left: SplitColumn;
  right: SplitColumn;
  footerTip?: string;
}

const ACCENT: Record<string, string> = {
  blue: COLORS.blueLight,
  ok: COLORS.ok,
  warn: COLORS.warn,
  bad: COLORS.bad,
};

export const ComparisonSplit: React.FC<ComparisonSplitProps> = ({
  pill,
  title,
  left,
  right,
  footerTip,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const head = spring({ frame, fps, config: { damping: 16, stiffness: 130 } });

  const renderCol = (col: SplitColumn, colIdx: number) => {
    const accent = ACCENT[col.accent || (colIdx === 0 ? "blue" : "ok")];
    const cs = spring({
      frame: Math.max(0, frame - 8 - colIdx * 10),
      fps,
      config: { damping: 15, stiffness: 125 },
    });
    return (
      <div
        style={{
          flex: 1,
          opacity: cs,
          transform: `translateY(${interpolate(cs, [0, 1], [24, 0])}px)`,
          padding: "32px 36px",
          borderRadius: 22,
          background: COLORS.surface,
          border: `2px solid ${accent}77`,
          boxShadow: `0 22px 54px rgba(0,0,0,0.48), 0 0 28px ${accent}1a`,
          display: "flex",
          flexDirection: "column",
          gap: 18,
        }}
      >
        <div
          style={{
            alignSelf: "flex-start",
            padding: "6px 16px",
            borderRadius: 999,
            background: `${accent}22`,
            border: `1px solid ${accent}88`,
            color: accent,
            fontSize: 15,
            fontWeight: 800,
            letterSpacing: "0.08em",
            textTransform: "uppercase",
          }}
        >
          {col.badge}
        </div>
        <div style={{ fontSize: 38, fontWeight: 900, letterSpacing: "-0.02em" }}>{col.title}</div>
        <div style={{ display: "flex", flexDirection: "column", gap: 14, marginTop: 6 }}>
          {col.items.map((it, i) => {
            const rs = spring({
              frame: Math.max(0, frame - 20 - colIdx * 10 - i * 8),
              fps,
              config: { damping: 16, stiffness: 140 },
            });
            return (
              <div
                key={i}
                style={{
                  opacity: rs,
                  transform: `translateX(${interpolate(rs, [0, 1], [-14, 0])}px)`,
                  display: "flex",
                  alignItems: "flex-start",
                  gap: 14,
                  fontSize: 24,
                  lineHeight: 1.36,
                  color: "#E6EBF5",
                  fontWeight: 500,
                }}
              >
                <span style={{ color: accent, fontWeight: 900, fontSize: 24 }}>▸</span>
                <span>{it}</span>
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  return (
    <StageShell pill={pill}>
      <div
        style={{
          marginTop: 14,
          opacity: head,
          transform: `translateY(${interpolate(head, [0, 1], [16, 0])}px)`,
          fontSize: 54,
          fontWeight: 900,
          letterSpacing: "-0.025em",
        }}
      >
        {title}
      </div>

      <div style={{ flex: 1, display: "flex", gap: 32, marginTop: 28, marginBottom: 24 }}>
        {renderCol(left, 0)}
        {renderCol(right, 1)}
      </div>

      {footerTip && (
        <div
          style={{
            padding: "18px 26px",
            borderRadius: 16,
            background: "rgba(47,107,235,0.14)",
            border: "1.5px solid rgba(108,155,255,0.42)",
            fontSize: 22,
            fontWeight: 600,
            color: "#DCE7FF",
          }}
        >
          <span style={{ color: COLORS.blueLight, fontWeight: 800, marginRight: 10 }}>
            CCNA KEY TAKEAWAY:
          </span>
          {footerTip}
        </div>
      )}
    </StageShell>
  );
};
