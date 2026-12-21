import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, StageShell } from "../theme";

export interface OutroCardProps {
  durationSec: number;
  pill?: string;
  title: string;
  takeaways: string[];
  statsLine?: string;
  leftCardLabel?: string;
  rightCardLabel?: string;
}

export const OutroCard: React.FC<OutroCardProps> = ({
  pill = "GRADE S · LAB COMPLETE",
  title,
  takeaways,
  statsLine = "80 Free Browser IOS Labs · 69 Illustrated Lessons · No Install · No Sign-Up",
  leftCardLabel = "NEXT EPISODE",
  rightCardLabel = "FULL CCNA COURSE",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const head = spring({ frame, fps, config: { damping: 15, stiffness: 130 } });

  return (
    <StageShell pill={pill} pillAccent="ok">
      {/* Top half: Title + 3 compact Exam Takeaway pills (leaves bottom 420px clear for YouTube End Screen cards!) */}
      <div
        style={{
          marginTop: 12,
          opacity: head,
          transform: `translateY(${interpolate(head, [0, 1], [16, 0])}px)`,
        }}
      >
        <div style={{ fontSize: 52, fontWeight: 900, letterSpacing: "-0.025em" }}>{title}</div>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: `repeat(${Math.max(1, takeaways.length)}, 1fr)`,
            gap: 18,
            marginTop: 22,
          }}
        >
          {takeaways.map((tk, i) => {
            const s = spring({
              frame: Math.max(0, frame - 10 - i * 7),
              fps,
              config: { damping: 16, stiffness: 140 },
            });
            return (
              <div
                key={i}
                style={{
                  opacity: s,
                  transform: `translateY(${interpolate(s, [0, 1], [16, 0])}px)`,
                  padding: "18px 22px",
                  borderRadius: 16,
                  background: COLORS.surface,
                  border: "1.5px solid rgba(69,192,138,0.42)",
                  fontSize: 21,
                  fontWeight: 600,
                  lineHeight: 1.35,
                  color: "#E8F5EE",
                }}
              >
                <span style={{ color: COLORS.ok, fontWeight: 900, marginRight: 10 }}>✓</span>
                {tk}
              </div>
            );
          })}
        </div>

        {/* Compact platform CTA ribbon cleanly above End Screen safe zone */}
        <div
          style={{
            marginTop: 22,
            padding: "16px 28px",
            borderRadius: 16,
            background: "linear-gradient(90deg, rgba(47,107,235,0.22), rgba(69,192,138,0.18))",
            border: "1.5px solid rgba(108,155,255,0.50)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <span style={{ fontSize: 22, fontWeight: 700, color: "#E6EEFF" }}>{statsLine}</span>
          <span
            style={{
              fontFamily: "'JetBrains Mono', monospace",
              fontSize: 24,
              fontWeight: 800,
              color: "#7CF2BE",
            }}
          >
            lab4net.com
          </span>
        </div>
      </div>

      {/* Bottom YouTube End-Screen Safe Zone (Left & Right 16:9 card frames) */}
      <div
        style={{
          height: 360,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          gap: 64,
          paddingBottom: 6,
        }}
      >
        {[leftCardLabel, rightCardLabel].map((lbl, idx) => (
          <div
            key={idx}
            style={{
              width: 560,
              height: 324,
              borderRadius: 18,
              border: "1.5px dashed rgba(108,155,255,0.34)",
              background: "rgba(15,18,26,0.52)",
              display: "flex",
              alignItems: "flex-start",
              justifyContent: "center",
              paddingTop: 14,
            }}
          >
            <span
              style={{
                fontSize: 15,
                fontWeight: 800,
                letterSpacing: "0.10em",
                color: "rgba(155,165,184,0.72)",
                textTransform: "uppercase",
              }}
            >
              {lbl}
            </span>
          </div>
        ))}
      </div>
    </StageShell>
  );
};
