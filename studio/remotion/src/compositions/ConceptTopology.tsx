import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, StageShell } from "../theme";

export interface TopoNode {
  id: string;
  label: string;
  sublabel?: string;
  x: number; // 0..1600
  y: number; // 0..500
  kind: "router" | "switch" | "pc" | "server" | "cloud";
  state?: "ok" | "warn" | "bad" | "neutral";
}

export interface TopoLink {
  from: string;
  to: string;
  label?: string;
  state?: "ok" | "cut" | "backup" | "neutral";
  cutAtSec?: number;
  healAtSec?: number;
}

export interface PacketAnim {
  path: string[];
  color?: string;
  startSec: number;
  endSec: number;
  label?: string;
}

export interface TakeawayItem {
  kicker: string;
  text: string;
  accent?: "blue" | "ok" | "warn" | "bad";
}

export interface ConceptTopologyProps {
  durationSec: number;
  pill: string;
  title: string;
  subtitle?: string;
  nodes: TopoNode[];
  links: TopoLink[];
  packets?: PacketAnim[];
  takeaways?: TakeawayItem[];
}

const ACCENT_HEX: Record<string, string> = {
  blue: COLORS.blueLight,
  ok: COLORS.ok,
  warn: COLORS.warn,
  bad: COLORS.bad,
  neutral: "#7E8AA2",
};

export const ConceptTopology: React.FC<ConceptTopologyProps> = ({
  pill,
  title,
  subtitle,
  nodes,
  links,
  packets = [],
  takeaways = [],
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;

  const headSpring = spring({ frame, fps, config: { damping: 16, stiffness: 130 } });
  const nodeMap = new Map(nodes.map((n) => [n.id, n]));

  return (
    <StageShell pill={pill}>
      {/* Header */}
      <div
        style={{
          marginTop: 14,
          opacity: headSpring,
          transform: `translateY(${interpolate(headSpring, [0, 1], [18, 0])}px)`,
        }}
      >
        <div
          style={{
            fontSize: 54,
            fontWeight: 900,
            letterSpacing: "-0.025em",
            lineHeight: 1.08,
          }}
        >
          {title}
        </div>
        {subtitle && (
          <div style={{ fontSize: 25, color: COLORS.muted, marginTop: 8, fontWeight: 500 }}>
            {subtitle}
          </div>
        )}
      </div>

      {/* Animated Topology Canvas */}
      <div
        style={{
          flex: 1,
          marginTop: 22,
          marginBottom: 22,
          borderRadius: 22,
          background: "rgba(18, 22, 31, 0.88)",
          border: "1.5px solid rgba(108,155,255,0.26)",
          boxShadow: "0 24px 60px rgba(0,0,0,0.48)",
          position: "relative",
          overflow: "hidden",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <svg viewBox="0 0 1600 500" width="100%" height="100%">
          <defs>
            {/* userSpaceOnUse prevents Chromium from collapsing 0-height horizontal/vertical <line> filters! */}
            <filter
              id="glowSoft"
              filterUnits="userSpaceOnUse"
              x="-120"
              y="-120"
              width="1840"
              height="740"
            >
              <feGaussianBlur stdDeviation="5.5" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Links */}
          {links.map((lk, idx) => {
            const a = nodeMap.get(lk.from);
            const b = nodeMap.get(lk.to);
            if (!a || !b) return null;

            const drawProg = spring({
              frame: Math.max(0, frame - 8 - idx * 4),
              fps,
              config: { damping: 18, stiffness: 120 },
            });
            const x2 = interpolate(drawProg, [0, 1], [a.x, b.x]);
            const y2 = interpolate(drawProg, [0, 1], [a.y, b.y]);

            const isHealed = lk.healAtSec != null && sec >= lk.healAtSec;
            const isCut =
              !isHealed &&
              (lk.state === "cut" || (lk.cutAtSec != null && sec >= lk.cutAtSec));

            const stroke = isCut
              ? COLORS.bad
              : isHealed || lk.state === "ok"
              ? COLORS.ok
              : lk.state === "backup"
              ? COLORS.blueLight
              : "#5E6B85";

            const mx = (a.x + b.x) / 2;
            const my = (a.y + b.y) / 2;
            // Place link labels cleanly below the line so moving packet labels above never collide
            const lblY = my + 26;

            return (
              <g key={`${lk.from}-${lk.to}-${idx}`}>
                <line
                  x1={a.x}
                  y1={a.y}
                  x2={x2}
                  y2={y2}
                  stroke={stroke}
                  strokeWidth={isCut ? 5 : isHealed ? 6 : 4.5}
                  strokeDasharray={isCut ? "14 10" : undefined}
                  strokeLinecap="round"
                  opacity={drawProg}
                  filter={isHealed || isCut ? "url(#glowSoft)" : undefined}
                />
                {lk.label && (
                  <g opacity={drawProg}>
                    <rect
                      x={mx - 92}
                      y={lblY}
                      width={184}
                      height={30}
                      rx={15}
                      fill={isCut ? "rgba(56,14,20,0.95)" : "rgba(13,17,26,0.95)"}
                      stroke={stroke}
                      strokeWidth={1.5}
                    />
                    <text
                      x={mx}
                      y={lblY + 20}
                      textAnchor="middle"
                      fill={isCut ? "#FFA6AE" : "#E2EAFA"}
                      fontSize="14.5"
                      fontWeight="700"
                      fontFamily="'JetBrains Mono', monospace"
                    >
                      {lk.label}
                    </text>
                  </g>
                )}
                {isCut && (
                  <g transform={`translate(${mx}, ${my})`}>
                    <circle r="19" fill={COLORS.bad} filter="url(#glowSoft)" />
                    <path
                      d="M-7 -7 L7 7 M7 -7 L-7 7"
                      stroke="#fff"
                      strokeWidth="3.6"
                      strokeLinecap="round"
                    />
                  </g>
                )}
              </g>
            );
          })}

          {/* Animated Glowing Packets */}
          {packets.map((pkt, pi) => {
            if (sec < pkt.startSec || sec > pkt.endSec || pkt.path.length < 2) return null;
            const pts = pkt.path
              .map((id) => nodeMap.get(id))
              .filter((n): n is TopoNode => Boolean(n));
            if (pts.length < 2) return null;

            const segCount = pts.length - 1;
            const p = (sec - pkt.startSec) / Math.max(0.05, pkt.endSec - pkt.startSec);
            const scaled = Math.min(segCount - 0.0001, Math.max(0, p * segCount));
            const segIdx = Math.floor(scaled);
            const localT = scaled - segIdx;
            const px = interpolate(localT, [0, 1], [pts[segIdx].x, pts[segIdx + 1].x]);
            const py = interpolate(localT, [0, 1], [pts[segIdx].y, pts[segIdx + 1].y]);
            const col = pkt.color || COLORS.ok;
            const pillW = pkt.label ? Math.max(88, pkt.label.length * 10 + 24) : 0;

            return (
              <g key={`pkt-${pi}`} transform={`translate(${px}, ${py})`}>
                <circle r="18" fill={col} opacity="0.30" filter="url(#glowSoft)" />
                <circle r="10" fill={col} stroke="#FFFFFF" strokeWidth="2.4" />
                {pkt.label && (
                  <g transform="translate(0, -34)">
                    <rect
                      x={-pillW / 2}
                      y={-14}
                      width={pillW}
                      height={26}
                      rx={13}
                      fill="rgba(10,13,20,0.94)"
                      stroke={col}
                      strokeWidth={1.6}
                    />
                    <text
                      y={4}
                      textAnchor="middle"
                      fill="#FFFFFF"
                      fontSize="13.5"
                      fontWeight="800"
                      fontFamily="'JetBrains Mono', monospace"
                    >
                      {pkt.label}
                    </text>
                  </g>
                )}
              </g>
            );
          })}

          {/* Nodes */}
          {nodes.map((nd, idx) => {
            const sc = spring({
              frame: Math.max(0, frame - 4 - idx * 3),
              fps,
              config: { damping: 14, stiffness: 150 },
            });
            const stroke = ACCENT_HEX[nd.state || "blue"] || COLORS.blueLight;
            const isRound = nd.kind === "router" || nd.kind === "cloud";

            return (
              <g
                key={nd.id}
                transform={`translate(${nd.x}, ${nd.y}) scale(${sc})`}
              >
                {isRound ? (
                  <circle
                    r="54"
                    fill="#101522"
                    stroke={stroke}
                    strokeWidth="3.5"
                    filter="url(#glowSoft)"
                  />
                ) : (
                  <rect
                    x="-76"
                    y="-44"
                    width="152"
                    height="88"
                    rx="16"
                    fill="#101522"
                    stroke={stroke}
                    strokeWidth="3.2"
                    filter="url(#glowSoft)"
                  />
                )}
                <text
                  y={nd.sublabel ? -4 : 8}
                  textAnchor="middle"
                  fill="#FFFFFF"
                  fontSize="26"
                  fontWeight="800"
                  fontFamily="'Inter', sans-serif"
                >
                  {nd.label}
                </text>
                {nd.sublabel && (
                  <text
                    y="22"
                    textAnchor="middle"
                    fill="#9FB1CE"
                    fontSize="16"
                    fontWeight="600"
                    fontFamily="'JetBrains Mono', monospace"
                  >
                    {nd.sublabel}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>

      {/* Bottom Takeaway Strip */}
      {takeaways.length > 0 && (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: `repeat(${takeaways.length}, 1fr)`,
            gap: 20,
          }}
        >
          {takeaways.map((tk, idx) => {
            const s = spring({
              frame: Math.max(0, frame - 22 - idx * 8),
              fps,
              config: { damping: 16, stiffness: 130 },
            });
            const col = ACCENT_HEX[tk.accent || "blue"];
            return (
              <div
                key={idx}
                style={{
                  opacity: s,
                  transform: `translateY(${interpolate(s, [0, 1], [18, 0])}px)`,
                  padding: "18px 22px",
                  borderRadius: 16,
                  background: COLORS.surface,
                  border: `1.5px solid ${col}66`,
                }}
              >
                <div
                  style={{
                    fontSize: 14,
                    fontWeight: 800,
                    letterSpacing: "0.08em",
                    textTransform: "uppercase",
                    color: col,
                    marginBottom: 6,
                  }}
                >
                  {tk.kicker}
                </div>
                <div style={{ fontSize: 21, fontWeight: 600, lineHeight: 1.32, color: COLORS.text }}>
                  {tk.text}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </StageShell>
  );
};
