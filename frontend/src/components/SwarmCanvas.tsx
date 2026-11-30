"use client";

import React, { useEffect, useRef, useState } from "react";
import { ClusterNodeTelemetry, Lang } from "@/types/prismtwin";

interface SwarmCanvasProps {
  clusters: ClusterNodeTelemetry[];
  streisandProb: number;
  activeTick: number;
  triggerTick: number;
  populationSize: number;
  selectedClusterId: string | null;
  onSelectCluster: (cluster: ClusterNodeTelemetry) => void;
  lang: Lang;
}

const EDGES: [string, string][] = [
  ["MemeMaker", "Skeptic"],
  ["MemeMaker", "Opportunist"],
  ["Skeptic", "PanicTrader"],
  ["Opportunist", "PanicTrader"],
  ["Opportunist", "Loyalist"],
  ["FactChecker", "Opportunist"],
  ["FactChecker", "Loyalist"],
  ["FactChecker", "PanicTrader"],
];

interface Particle {
  clusterIdx: number;
  angle: number;
  radiusFrac: number;
  speed: number;
  size: number;
  phase: number;
}

interface SignalPulse {
  edgeIdx: number;
  progress: number;
  speed: number;
  isThreat: boolean;
}

function getClusterColor(panicPct: number, avgSentiment: number): { r: number; g: number; b: number; hex: string } {
  if (panicPct >= 52 || avgSentiment < -0.35) return { r: 255, g: 59, b: 92, hex: "#ff3b5c" };
  if (panicPct >= 26 || avgSentiment < -0.1) return { r: 245, g: 158, b: 11, hex: "#f59e0b" };
  if (avgSentiment > 0.22) return { r: 16, g: 185, b: 129, hex: "#10b981" };
  return { r: 34, g: 211, b: 238, hex: "#22d3ee" };
}

export const SwarmCanvas = React.memo(function SwarmCanvas({
  clusters,
  streisandProb,
  activeTick,
  triggerTick,
  populationSize,
  selectedClusterId,
  onSelectCluster,
  lang,
}: SwarmCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const clustersRef = useRef(clusters);
  const selectedRef = useRef(selectedClusterId);
  const activeTickRef = useRef(activeTick);
  const triggerTickRef = useRef(triggerTick);
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const hoveredRef = useRef<string | null>(null);

  clustersRef.current = clusters;
  selectedRef.current = selectedClusterId;
  activeTickRef.current = activeTick;
  triggerTickRef.current = triggerTick;
  hoveredRef.current = hoveredId;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Seed 540 orbiting agent particles distributed across the 6 gravity wells
    const particles: Particle[] = [];
    for (let i = 0; i < 540; i++) {
      particles.push({
        clusterIdx: i % 6,
        angle: (i * 2.39996) % (Math.PI * 2),
        radiusFrac: 0.35 + ((i * 17) % 100) / 100 * 1.15,
        speed: (0.004 + ((i * 13) % 10) * 0.0008) * (i % 2 === 0 ? 1 : -1),
        size: 1.0 + ((i * 7) % 3) * 0.55,
        phase: (i * 0.37) % (Math.PI * 2),
      });
    }

    const pulses: SignalPulse[] = [];
    for (let i = 0; i < 28; i++) {
      pulses.push({
        edgeIdx: i % EDGES.length,
        progress: (i * 0.13) % 1,
        speed: 0.0055 + (i % 5) * 0.0018,
        isThreat: i % 3 !== 0,
      });
    }

    let rafId = 0;
    let frame = 0;

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };

    resize();
    window.addEventListener("resize", resize);

    const draw = () => {
      frame += 1;
      const rect = canvas.getBoundingClientRect();
      const w = rect.width;
      const h = rect.height;
      ctx.clearRect(0, 0, w, h);

      // Subtle architectural coordinate grid & concentric telemetry rings
      ctx.save();
      ctx.strokeStyle = "rgba(255, 255, 255, 0.032)";
      ctx.lineWidth = 1;
      const gridStep = 44;
      for (let gx = gridStep; gx < w; gx += gridStep) {
        ctx.beginPath();
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, h);
        ctx.stroke();
      }
      for (let gy = gridStep; gy < h; gy += gridStep) {
        ctx.beginPath();
        ctx.moveTo(0, gy);
        ctx.lineTo(w, gy);
        ctx.stroke();
      }

      const cx = w * 0.5;
      const cy = h * 0.52;
      for (const rFrac of [0.22, 0.38, 0.54]) {
        ctx.beginPath();
        ctx.arc(cx, cy, Math.min(w, h) * rFrac, 0, Math.PI * 2);
        ctx.strokeStyle = "rgba(34, 211, 238, 0.055)";
        ctx.setLineDash([3, 6]);
        ctx.stroke();
      }
      ctx.setLineDash([]);
      ctx.restore();

      const curClusters = clustersRef.current;
      if (!curClusters.length) {
        rafId = requestAnimationFrame(draw);
        return;
      }

      // Map cluster logical coords (0..100) cleanly inside canvas with safe padding
      const posMap = new Map<string, { x: number; y: number; r: number; c: ClusterNodeTelemetry; col: ReturnType<typeof getClusterColor> }>();
      const minDim = Math.min(w, h);
      curClusters.forEach((c) => {
        const px = w * (0.12 + (c.x / 100) * 0.76);
        const py = h * (0.14 + (c.y / 100) * 0.72);
        const radius = Math.max(22, Math.min(44, minDim * 0.055 + c.share_pct * 0.45));
        posMap.set(c.id, { x: px, y: py, r: radius, c, col: getClusterColor(c.panic_pct, c.avg_sentiment) });
      });

      // Blue Team intervention expanding shockwave ring when activeTick >= triggerTick
      const dtBlue = activeTickRef.current - triggerTickRef.current;
      if (dtBlue >= 0 && dtBlue <= 6) {
        const waveR = ((frame * 1.4) % (minDim * 0.65));
        const alpha = Math.max(0, 0.28 * (1 - waveR / (minDim * 0.65)));
        ctx.beginPath();
        ctx.arc(cx, cy, waveR, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(34, 211, 238, ${alpha.toFixed(3)})`;
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }

      // 1. Curved For-You propagation arcs + travelling signal pulses
      EDGES.forEach(([aId, bId], edgeIdx) => {
        const a = posMap.get(aId);
        const b = posMap.get(bId);
        if (!a || !b) return;
        const heat = (a.c.panic_pct + b.c.panic_pct) / 2;
        const mx = (a.x + b.x) / 2 + (a.y - b.y) * 0.08;
        const my = (a.y + b.y) / 2 + (b.x - a.x) * 0.08;

        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.quadraticCurveTo(mx, my, b.x, b.y);
        ctx.strokeStyle = heat > 42 ? "rgba(255, 59, 92, 0.24)" : "rgba(34, 211, 238, 0.13)";
        ctx.lineWidth = heat > 42 ? 1.4 : 0.9;
        ctx.stroke();

        // Draw animated signal packets along edge
        pulses.forEach((p) => {
          if (p.edgeIdx !== edgeIdx) return;
          p.progress = (p.progress + p.speed * (1 + heat / 90)) % 1;
          const t = p.progress;
          const inv = 1 - t;
          const sx = inv * inv * a.x + 2 * inv * t * mx + t * t * b.x;
          const sy = inv * inv * a.y + 2 * inv * t * my + t * t * b.y;
          const isHot = heat > 38 && p.isThreat;

          ctx.beginPath();
          ctx.arc(sx, sy, isHot ? 2.4 : 1.7, 0, Math.PI * 2);
          ctx.fillStyle = isHot ? "rgba(255, 59, 92, 0.92)" : "rgba(34, 211, 238, 0.85)";
          ctx.fill();
        });
      });

      // 2. Orbiting micro-agent swarm particles around each behavioral gravity well
      particles.forEach((pt) => {
        const c = curClusters[pt.clusterIdx % curClusters.length];
        if (!c) return;
        const node = posMap.get(c.id);
        if (!node) return;
        const panicBoost = 1 + (c.panic_pct / 100) * 1.6;
        pt.angle += pt.speed * panicBoost;
        const orbitR = node.r * (0.95 + pt.radiusFrac * 0.85) + Math.sin(frame * 0.03 + pt.phase) * 3.5;
        const px = node.x + Math.cos(pt.angle) * orbitR;
        const py = node.y + Math.sin(pt.angle) * orbitR * 0.82;

        ctx.beginPath();
        ctx.arc(px, py, pt.size, 0, Math.PI * 2);
        const alpha = 0.25 + (c.exposed_pct / 100) * 0.55;
        ctx.fillStyle = `rgba(${node.col.r}, ${node.col.g}, ${node.col.b}, ${alpha.toFixed(2)})`;
        ctx.fill();
      });

      // 3. Glowing behavioral gravity-well cores
      curClusters.forEach((c) => {
        const node = posMap.get(c.id);
        if (!node) return;
        const { x, y, r, col } = node;
        const isSelected = selectedRef.current === c.id;
        const isHovered = hoveredRef.current === c.id;

        // Soft radial bloom
        const grad = ctx.createRadialGradient(x, y, r * 0.15, x, y, r * 1.9);
        grad.addColorStop(0, `rgba(${col.r}, ${col.g}, ${col.b}, 0.36)`);
        grad.addColorStop(0.55, `rgba(${col.r}, ${col.g}, ${col.b}, 0.08)`);
        grad.addColorStop(1, "rgba(0, 0, 0, 0)");
        ctx.beginPath();
        ctx.arc(x, y, r * 1.9, 0, Math.PI * 2);
        ctx.fillStyle = grad;
        ctx.fill();

        // Pulsing panic sonar ring if high panic
        if (c.panic_pct >= 35) {
          const pulseR = r + ((frame * 0.65) % 24);
          const pAlpha = Math.max(0, 0.55 * (1 - (pulseR - r) / 24));
          ctx.beginPath();
          ctx.arc(x, y, pulseR, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(${col.r}, ${col.g}, ${col.b}, ${pAlpha.toFixed(2)})`;
          ctx.lineWidth = 1.2;
          ctx.stroke();
        }

        // Core glass disc
        ctx.beginPath();
        ctx.arc(x, y, r * 0.72, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(6, 10, 20, 0.86)";
        ctx.fill();
        ctx.lineWidth = isSelected || isHovered ? 2.2 : 1.3;
        ctx.strokeStyle = isSelected ? "#ffffff" : col.hex;
        ctx.stroke();

        // Crisp center panic metric
        ctx.fillStyle = "#ffffff";
        ctx.font = "700 13px ui-monospace, SFMono-Regular, Menlo, monospace";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(`${Math.round(c.panic_pct)}%`, x, y);
      });

      rafId = requestAnimationFrame(draw);
    };

    rafId = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
    };
  }, []);

  // Pointer hit-testing for clicking/hovering clusters directly on canvas
  const findClusterAt = (e: React.MouseEvent<HTMLCanvasElement>): ClusterNodeTelemetry | null => {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;
    for (const c of clusters) {
      const px = rect.width * (0.12 + (c.x / 100) * 0.76);
      const py = rect.height * (0.14 + (c.y / 100) * 0.72);
      if (Math.hypot(mx - px, my - py) <= 42) return c;
    }
    return null;
  };

  return (
    <div className="relative h-[370px] w-full overflow-hidden rounded-2xl border border-white/[0.08] bg-[#04070f] shadow-[inset_0_0_80px_rgba(0,0,0,0.85)]">
      <canvas
        ref={canvasRef}
        onClick={(e) => {
          const hit = findClusterAt(e);
          if (hit) onSelectCluster(hit);
        }}
        onMouseMove={(e) => {
          const hit = findClusterAt(e);
          setHoveredId(hit ? hit.id : null);
        }}
        onMouseLeave={() => setHoveredId(null)}
        className={`h-full w-full ${hoveredId ? "cursor-pointer" : "cursor-crosshair"}`}
      />

      {/* Crisp DOM-rendered floating cluster labels (sharper than canvas text for CJK!) */}
      {clusters.map((c) => {
        const leftPct = 12 + (c.x / 100) * 76;
        const topPct = 14 + (c.y / 100) * 72;
        const isSelected = selectedClusterId === c.id;
        return (
          <button
            key={c.id}
            onClick={() => onSelectCluster(c)}
            style={{ left: `${leftPct}%`, top: `${topPct}%` }}
            className="pointer-events-auto absolute -translate-x-1/2 translate-y-6 rounded-full border border-white/10 bg-[#050812]/80 px-2.5 py-0.5 text-[11px] font-medium text-slate-200 backdrop-blur-md transition hover:border-cyan-400/60 hover:text-white"
          >
            <span className={isSelected ? "text-cyan-300" : ""}>{c.label[lang]}</span>
            <span className="ml-1.5 font-mono text-[10px] text-slate-400">{Math.round(c.exposed_pct)}%</span>
          </button>
        );
      })}

      {/* Top-Left Live Field Badge */}
      <div className="pointer-events-none absolute left-4 top-3.5 flex items-center gap-2.5">
        <span className="relative flex h-2 w-2">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-cyan-400 opacity-75" />
          <span className="relative inline-flex h-2 w-2 rounded-full bg-cyan-400" />
        </span>
        <span className="text-xs font-medium tracking-wide text-slate-200">
          {lang === "zh"
            ? `群体认知场 · ${populationSize.toLocaleString()} 智能体实时演算`
            : `Cognitive Field · ${populationSize.toLocaleString()} Active Agents`}
        </span>
        <span className="hidden rounded border border-white/10 bg-white/[0.04] px-2 py-0.5 text-[10px] text-slate-400 sm:inline">
          {lang === "zh" ? "点击任意集群追问动机" : "Click any cluster to interrogate"}
        </span>
      </div>

      {/* Top-Right Streisand Alert Pill */}
      {streisandProb >= 35 && (
        <div className="pointer-events-none absolute right-4 top-3.5 flex items-center gap-1.5 rounded-full border border-[#ff3b5c]/50 bg-[#ff3b5c]/15 px-3 py-1 text-xs font-semibold text-rose-200 backdrop-blur-md">
          <span className="h-1.5 w-1.5 rounded-full bg-[#ff3b5c]" />
          {lang === "zh" ? `史翠珊反弹 ${streisandProb}%` : `Streisand Rebound ${streisandProb}%`}
        </div>
      )}
    </div>
  );
});
