import React from "react";
import { Composition } from "remotion";
import {
  ConceptTopology,
  ConceptTopologyProps,
} from "./compositions/ConceptTopology";
import { ExamTrapCard, ExamTrapCardProps } from "./compositions/ExamTrapCard";
import {
  ComparisonSplit,
  ComparisonSplitProps,
} from "./compositions/ComparisonSplit";
import { OutroCard, OutroCardProps } from "./compositions/OutroCard";

const FPS = 30;

const calcFrames = ({ props }: { props: { durationSec?: number } }) => ({
  durationInFrames: Math.max(30, Math.round((props.durationSec ?? 8) * FPS)),
});

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition<any, ConceptTopologyProps>
        id="ConceptTopology"
        component={ConceptTopology}
        durationInFrames={300}
        fps={FPS}
        width={1920}
        height={1080}
        calculateMetadata={calcFrames}
        defaultProps={{
          durationSec: 10,
          pill: "CCNA 200-301 · CONCEPT DIAGRAM",
          title: "OSPF Triangle Auto-Failover",
          subtitle: "Cut the direct link — routers flood LSAs and reroute through R3 automatically",
          nodes: [
            { id: "pc1", label: "PC1", sublabel: ".1.10", x: 180, y: 240, kind: "pc", state: "blue" },
            { id: "r1", label: "R1", sublabel: "Area 0", x: 520, y: 180, kind: "router", state: "ok" },
            { id: "r2", label: "R2", sublabel: "Area 0", x: 1080, y: 180, kind: "router", state: "ok" },
            { id: "r3", label: "R3", sublabel: "Backup", x: 800, y: 390, kind: "router", state: "ok" },
            { id: "pc2", label: "PC2", sublabel: ".2.10", x: 1420, y: 240, kind: "pc", state: "blue" },
          ],
          links: [
            { from: "pc1", to: "r1", state: "ok" },
            { from: "r1", to: "r2", label: "COST 2 (CUT)", state: "ok", cutAtSec: 3.5 },
            { from: "r1", to: "r3", label: "COST 3", state: "backup", healAtSec: 4.5 },
            { from: "r3", to: "r2", state: "backup", healAtSec: 4.5 },
            { from: "r2", to: "pc2", state: "ok" },
          ],
          packets: [
            { path: ["pc1", "r1", "r2", "pc2"], color: "#45C08A", startSec: 1.0, endSec: 3.2, label: "ICMP" },
            { path: ["pc1", "r1", "r3", "r2", "pc2"], color: "#6C9BFF", startSec: 5.0, endSec: 8.8, label: "REROUTED" },
          ],
          takeaways: [
            { kicker: "LINK-STATE MAP", text: "Every router in Area 0 shares the same LSDB.", accent: "blue" },
            { kicker: "FAST CONVERGENCE", text: "Dead link triggers instant SPF recalculation.", accent: "ok" },
            { kicker: "EXAM METRIC", text: "OSPF uses Cost (AD 110), not hop count.", accent: "warn" },
          ],
        }}
      />

      <Composition<any, ExamTrapCardProps>
        id="ExamTrapCard"
        component={ExamTrapCard}
        durationInFrames={240}
        fps={FPS}
        width={1920}
        height={1080}
        calculateMetadata={calcFrames}
        defaultProps={{
          durationSec: 8,
          pill: "3-SECOND CCNA TRAP TEST",
          question: "Ping works in 3ms, but downloads crawl. What's the clue?",
          cliSnippet: "SW1# show interfaces status\nGi0/1   connected   1   full   100   10/100/1000BaseTX",
          countdownStartSec: 1.5,
          revealSec: 4.5,
          answerTitle: "Missing 'a-' prefix = hard-coded Full Duplex!",
          answerBody: "When SW1 forces full/100 and R1 stays auto, R1 falls back to Half Duplex — triggering late collisions on R1 and CRC/runts on SW1.",
          ruleBadge: "CCNA 200-301 V2.0 · TOPIC 1.1",
        }}
      />

      <Composition<any, ComparisonSplitProps>
        id="ComparisonSplit"
        component={ComparisonSplit}
        durationInFrames={240}
        fps={FPS}
        width={1920}
        height={1080}
        calculateMetadata={calcFrames}
        defaultProps={{
          durationSec: 8,
          pill: "CCNA CONCEPT COMPARISON",
          title: "Static Routing vs Single-Area OSPF",
          left: {
            badge: "STATIC ROUTES",
            title: "Manual & Fixed",
            accent: "warn",
            items: [
              "AD 1 — lowest administrative distance",
              "Zero protocol overhead or Hello traffic",
              "Does NOT reroute around a remote link cut",
            ],
          },
          right: {
            badge: "SINGLE-AREA OSPF",
            title: "Dynamic & Self-Healing",
            accent: "ok",
            items: [
              "AD 110 — lowest cumulative Cost wins",
              "Neighbors exchange Hellos & flood LSAs",
              "Auto-converges around cable cuts in seconds",
            ],
          },
          footerTip: "Use passive-interface on user LANs so OSPF Hellos don't spam PCs.",
        }}
      />

      <Composition<any, OutroCardProps>
        id="OutroCard"
        component={OutroCard}
        durationInFrames={240}
        fps={FPS}
        width={1920}
        height={1080}
        calculateMetadata={calcFrames}
        defaultProps={{
          durationSec: 8,
          pill: "GRADE S · LAB COMPLETE",
          title: "3 CCNA Exam Rules to Lock In",
          takeaways: [
            "No 'a-' prefix in show int status means hard-coded speed/duplex.",
            "Late collisions live on the Half-Duplex side; CRCs & runts on Full.",
            "Fix both ends cleanly with no speed + no duplex (auto-negotiate).",
          ],
        }}
      />
    </>
  );
};
