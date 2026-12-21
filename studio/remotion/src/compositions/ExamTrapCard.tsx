import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, StageShell } from "../theme";

export interface ExamTrapCardProps {
  durationSec: number;
  pill?: string;
  question: string;
  cliSnippet?: string;
  countdownStartSec: number;
  revealSec: number;
  answerTitle: string;
  answerBody: string;
  ruleBadge?: string;
}

export const ExamTrapCard: React.FC<ExamTrapCardProps> = ({
  pill = "3-SECOND CCNA TRAP TEST",
  question,
  cliSnippet,
  countdownStartSec,
  revealSec,
  answerTitle,
  answerBody,
  ruleBadge = "CCNA 200-301 EXAM RULE",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;

  const entry = spring({ frame, fps, config: { damping: 16, stiffness: 130 } });
  const isRevealed = sec >= revealSec;
  const revealSpring = isRevealed
    ? spring({
        frame: Math.max(0, Math.round((sec - revealSec) * fps)),
        fps,
        config: { damping: 14, stiffness: 150 },
      })
    : 0;

  const cdSpan = Math.max(1.0, revealSec - countdownStartSec);
  const cdProgress = Math.min(1, Math.max(0, (sec - countdownStartSec) / cdSpan));
  const remaining = Math.max(0, Math.ceil((1 - cdProgress) * 3));
  const r = 64;
  const circ = 2 * Math.PI * r;

  return (
    <StageShell pill={pill} pillAccent={isRevealed ? "ok" : "warn"}>
      <div
        style={{
          flex: 1,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          gap: 30,
          opacity: entry,
          transform: `translateY(${interpolate(entry, [0, 1], [20, 0])}px)`,
        }}
      >
        {/* Question + Countdown Ring Row */}
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 40 }}>
          <div style={{ flex: 1 }}>
            <div
              style={{
                fontSize: 52,
                fontWeight: 900,
                lineHeight: 1.12,
                letterSpacing: "-0.025em",
                color: COLORS.text,
              }}
            >
              {question}
            </div>
          </div>

          {/* 3-2-1 Ring */}
          <div style={{ width: 164, height: 164, position: "relative", flexShrink: 0 }}>
            <svg viewBox="0 0 160 160" width="164" height="164">
              <circle
                cx="80"
                cy="80"
                r={r}
                fill="rgba(20,23,31,0.9)"
                stroke="rgba(255,255,255,0.12)"
                strokeWidth="10"
              />
              <circle
                cx="80"
                cy="80"
                r={r}
                fill="none"
                stroke={isRevealed ? COLORS.ok : COLORS.warn}
                strokeWidth="10"
                strokeLinecap="round"
                strokeDasharray={circ}
                strokeDashoffset={isRevealed ? 0 : circ * cdProgress}
                transform="rotate(-90 80 80)"
              />
              <text
                x="80"
                y="94"
                textAnchor="middle"
                fill={isRevealed ? COLORS.ok : COLORS.warn}
                fontSize={isRevealed ? "52" : "58"}
                fontWeight="900"
                fontFamily="'Inter', sans-serif"
              >
                {isRevealed ? "✓" : remaining > 0 ? String(remaining) : "0"}
              </text>
            </svg>
          </div>
        </div>

        {/* Optional IOS CLI Block */}
        {cliSnippet && (
          <div
            style={{
              padding: "26px 32px",
              borderRadius: 18,
              background: "#0A0D13",
              border: `1.5px solid ${isRevealed ? "rgba(69,192,138,0.45)" : "rgba(245,195,90,0.45)"}`,
              boxShadow: "0 18px 46px rgba(0,0,0,0.55)",
            }}
          >
            <pre
              style={{
                margin: 0,
                fontFamily: "'JetBrains Mono', monospace",
                fontSize: 27,
                lineHeight: 1.5,
                color: "#E8EEF8",
                whiteSpace: "pre-wrap",
              }}
            >
              {cliSnippet}
            </pre>
          </div>
        )}

        {/* Answer Reveal Card */}
        <div
          style={{
            minHeight: 196,
            opacity: revealSpring,
            transform: `translateY(${interpolate(revealSpring, [0, 1], [24, 0])}px) scale(${interpolate(revealSpring, [0, 1], [0.96, 1])})`,
            padding: "28px 34px",
            borderRadius: 20,
            background: "linear-gradient(135deg, rgba(16,44,33,0.92), rgba(18,24,36,0.94))",
            border: "2px solid rgba(69,192,138,0.72)",
            boxShadow: "0 20px 50px rgba(0,0,0,0.55), 0 0 36px rgba(69,192,138,0.20)",
          }}
        >
          <div
            style={{
              fontSize: 15,
              fontWeight: 800,
              letterSpacing: "0.09em",
              textTransform: "uppercase",
              color: COLORS.ok,
              marginBottom: 8,
            }}
          >
            {ruleBadge}
          </div>
          <div style={{ fontSize: 34, fontWeight: 900, color: "#FFFFFF", marginBottom: 8 }}>
            {answerTitle}
          </div>
          <div style={{ fontSize: 24, fontWeight: 500, color: "#D6E4DD", lineHeight: 1.38 }}>
            {answerBody}
          </div>
        </div>
      </div>
    </StageShell>
  );
};
