import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export const COLORS = {
  bg: "#0D0E10",
  surface: "#14171F",
  surface2: "#191E29",
  border: "rgba(108, 155, 255, 0.24)",
  text: "#F2F4F8",
  muted: "#9BA5B8",
  blue: "#2F6BEB",
  blueLight: "#6C9BFF",
  ok: "#45C08A",
  warn: "#F5C35A",
  bad: "#FF6B77",
};

export const FONT_CSS = `
@font-face {
  font-family: 'Inter';
  src: url('${staticFile("fonts/inter-latin-wght-normal.woff2")}') format('woff2');
  font-weight: 100 900;
  font-display: block;
}
@font-face {
  font-family: 'JetBrains Mono';
  src: url('${staticFile("fonts/jetbrains-mono-latin-400-normal.woff2")}') format('woff2');
  font-weight: 400 700;
  font-display: block;
}
`;

export const Lab4NetLogo: React.FC<{ size?: number }> = ({ size = 42 }) => (
  <svg viewBox="0 0 32 32" width={size} height={size}>
    <rect width="32" height="32" rx="7" fill={COLORS.blue} />
    <path
      d="M10 9v9.5a4.5 4.5 0 0 0 4.5 4.5H22"
      fill="none"
      stroke="#fff"
      strokeWidth="3"
      strokeLinecap="round"
    />
    <circle cx="10" cy="9" r="3.25" fill="#fff" />
    <circle cx="22.5" cy="23" r="3.25" fill="#fff" />
    <circle cx="16.5" cy="23" r="2.4" fill="#fff" />
  </svg>
);

export const StageShell: React.FC<{
  pill: string;
  pillAccent?: "blue" | "ok" | "warn" | "bad";
  children: React.ReactNode;
}> = ({ pill, pillAccent = "blue", children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const drift = Math.sin((frame / fps) * 0.45) * 18;

  const accentMap = {
    blue: { bg: "rgba(47,107,235,0.16)", bd: "rgba(108,155,255,0.45)", tx: "#8AB2FF" },
    ok: { bg: "rgba(69,192,138,0.16)", bd: "rgba(69,192,138,0.48)", tx: "#6CE6B0" },
    warn: { bg: "rgba(245,195,90,0.16)", bd: "rgba(245,195,90,0.50)", tx: "#FFD97E" },
    bad: { bg: "rgba(255,107,119,0.16)", bd: "rgba(255,107,119,0.50)", tx: "#FF98A0" },
  }[pillAccent];

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.bg,
        color: COLORS.text,
        fontFamily: "'Inter', system-ui, sans-serif",
        overflow: "hidden",
      }}
    >
      <style>{FONT_CSS}</style>
      {/* Subtle animated dark grid + ambient volumetric glow */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage: `
            radial-gradient(ellipse 960px 540px at ${50 + drift * 0.15}% 14%, rgba(47,107,235,0.19), transparent 70%),
            radial-gradient(ellipse 720px 460px at ${82 - drift * 0.15}% 88%, rgba(69,192,138,0.11), transparent 70%),
            linear-gradient(rgba(255,255,255,0.026) 1px, transparent 1px),
            linear-gradient(90deg, rgba(255,255,255,0.026) 1px, transparent 1px)
          `,
          backgroundSize: "100% 100%, 100% 100%, 48px 48px, 48px 48px",
        }}
      />
      <div
        style={{
          position: "relative",
          zIndex: 2,
          width: "100%",
          height: "100%",
          padding: "56px 84px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          boxSizing: "border-box",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <Lab4NetLogo size={42} />
            <span style={{ fontSize: 28, fontWeight: 800, letterSpacing: "-0.02em" }}>
              Lab4Net
            </span>
          </div>
          <div
            style={{
              padding: "10px 22px",
              borderRadius: 999,
              background: accentMap.bg,
              border: `1.5px solid ${accentMap.bd}`,
              color: accentMap.tx,
              fontSize: 18,
              fontWeight: 800,
              letterSpacing: "0.08em",
              textTransform: "uppercase",
            }}
          >
            {pill}
          </div>
        </div>
        {children}
      </div>
    </AbsoluteFill>
  );
};
