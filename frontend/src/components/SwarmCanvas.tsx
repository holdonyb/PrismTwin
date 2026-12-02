"use client";

import React, { useEffect, useRef, useState } from "react";
import { ClusterNodeTelemetry, Lang } from "@/types/prismtwin";

interface SwarmCanvasProps {
  clusters: ClusterNodeTelemetry[];
  streisandProb: number;
  activeTick: number;
  triggerTick: number;
  populationSize: number;
  totalEdges?: number;
  loading?: boolean;
  progressPct?: number;
  progressStage?: number;
  progressText?: string;
  elapsedSec?: number;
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
  totalEdges,
  loading = false,
  progressPct = 0,
  progressStage = 0,
  progressText = "",
  elapsedSec = 0,
  selectedClusterId,
  onSelectCluster,
  lang,
}: SwarmCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const sizeRef = useRef({ w: 680, h: 370 });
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
    const ctx = canvas.getContext("2d", { alpha: true });
    if (!ctx) return;

    // 480 lightweight zero-allocation swarm particles
    const particles: Particle[] = Array.from({ length: 480 }, (_, i) => ({
      clusterIdx: i % 6,
      angle: (i * 2.39996) % (Math.PI * 2),
      radiusFrac: 0.35 + (((i * 17) % 100) / 100) * 1.15,
      speed: (0.0038 + ((i * 13) % 10) * 0.0007) * (i % 2 === 0 ? 1 : -1),
      size: 1.0 + ((i * 7) % 3) * 0.5,
      phase: (i * 0.37) % (Math.PI * 2),
    }));

    const pulses: SignalPulse[] = Array.from({ length: 24 }, (_, i) => ({
      edgeIdx: i % EDGES.length,
      progress: (i * 0.13) % 1,
      speed: 0.0055 + (i % 5) * 0.0016,
      isThreat: i % 3 !== 0,
    }));

    let rafId = 0;
    let frame = 0;
    let isVisible = true;

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      sizeRef.current = { w: rect.width, h: rect.height };
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };

    const onVisibility = () => {
      isVisible = !document.hidden;
    };

    resize();
    window.addEventListener("resize", resize);
    document.addEventListener("visibilitychange", onVisibility);

    const draw = () => {
      rafId = requestAnimationFrame(draw);
      if (!isVisible) return;

      frame += 1;
      const { w, h } = sizeRef.current;
      ctx.clearRect(0, 0, w, h);

      // Architectural wind-tunnel grid & polar telemetry arcs (zero per-frame allocation)
      ctx.strokeStyle = "rgba(255, 255, 255, 0.028)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let gx = 48; gx < w; gx += 48) {
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, h);
      }
      for (let gy = 48; gy < h; gy += 48) {
        ctx.moveTo(0, gy);
        ctx.lineTo(w, gy);
      }
      ctx.stroke();

      const cx = w * 0.5;
      const cy = h * 0.52;
      const minDim = Math.min(w, h);
      ctx.strokeStyle = "rgba(34, 211, 238, 0.05)";
      ctx.setLineDash([3, 6]);
      for (const rFrac of [0.24, 0.42, 0.58]) {
        ctx.beginPath();
        ctx.arc(cx, cy, minDim * rFrac, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.setLineDash([]);

      const curClusters = clustersRef.current;
      if (!curClusters.length) return;

      const posMap = new Map<
        string,
        { x: number; y: number; r: number; c: ClusterNodeTelemetry; col: ReturnType<typeof getClusterColor> }
      >();
      for (let i = 0; i < curClusters.length; i++) {
        const c = curClusters[i];
        const px = w * (0.12 + (c.x / 100) * 0.76);
        const py = h * (0.14 + (c.y / 100) * 0.72);
        const radius = Math.max(20, Math.min(40, minDim * 0.052 + c.share_pct * 0.4));
        posMap.set(c.id, { x: px, y: py, r: radius, c, col: getClusterColor(c.panic_pct, c.avg_sentiment) });
      }

      // Blue Team intervention shockwave ring
      const dtBlue = activeTickRef.current - triggerTickRef.current;
      if (dtBlue >= 0 && dtBlue <= 6) {
        const waveR = (frame * 1.45) % (minDim * 0.65);
        const alpha = Math.max(0, 0.28 * (1 - waveR / (minDim * 0.65)));
        ctx.beginPath();
        ctx.arc(cx, cy, waveR, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(34, 211, 238, ${alpha.toFixed(3)})`;
        ctx.lineWidth = 1.4;
        ctx.stroke();
      }

      // 1. Curved For-You signal arcs & travelling data packets
      for (let edgeIdx = 0; edgeIdx < EDGES.length; edgeIdx++) {
        const [aId, bId] = EDGES[edgeIdx];
        const a = posMap.get(aId);
        const b = posMap.get(bId);
        if (!a || !b) continue;
        const heat = (a.c.panic_pct + b.c.panic_pct) * 0.5;
        const mx = (a.x + b.x) * 0.5 + (a.y - b.y) * 0.08;
        const my = (a.y + b.y) * 0.5 + (b.x - a.x) * 0.08;

        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.quadraticCurveTo(mx, my, b.x, b.y);
        ctx.strokeStyle = heat > 42 ? "rgba(255, 59, 92, 0.22)" : "rgba(34, 211, 238, 0.12)";
        ctx.lineWidth = heat > 42 ? 1.3 : 0.85;
        ctx.stroke();

        for (let pi = 0; pi < pulses.length; pi++) {
          const p = pulses[pi];
          if (p.edgeIdx !== edgeIdx) continue;
          p.progress = (p.progress + p.speed * (1 + heat / 95)) % 1;
          const t = p.progress;
          const inv = 1 - t;
          const sx = inv * inv * a.x + 2 * inv * t * mx + t * t * b.x;
          const sy = inv * inv * a.y + 2 * inv * t * my + t * t * b.y;
          const isHot = heat > 38 && p.isThreat;

          ctx.fillStyle = isHot ? "rgba(255, 59, 92, 0.92)" : "rgba(34, 211, 238, 0.85)";
          ctx.beginPath();
          ctx.arc(sx, sy, isHot ? 2.2 : 1.6, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // 2. Orbiting swarm agent particles (fast fillRect sub-pixel batching)
      for (let i = 0; i < particles.length; i++) {
        const pt = particles[i];
        const c = curClusters[pt.clusterIdx % curClusters.length];
        if (!c) continue;
        const node = posMap.get(c.id);
        if (!node) continue;
        const panicBoost = 1 + (c.panic_pct / 100) * 1.5;
        pt.angle += pt.speed * panicBoost;
        const orbitR = node.r * (0.95 + pt.radiusFrac * 0.88) + Math.sin(frame * 0.03 + pt.phase) * 3.0;
        const px = node.x + Math.cos(pt.angle) * orbitR;
        const py = node.y + Math.sin(pt.angle) * orbitR * 0.82;

        const alpha = 0.24 + (c.exposed_pct / 100) * 0.56;
        ctx.fillStyle = `rgba(${node.col.r}, ${node.col.g}, ${node.col.b}, ${alpha.toFixed(2)})`;
        ctx.fillRect(px, py, pt.size, pt.size);
      }

      // 3. Precision crosshair cores (zero gradient GC allocations!)
      for (let i = 0; i < curClusters.length; i++) {
        const c = curClusters[i];
        const node = posMap.get(c.id);
        if (!node) continue;
        const { x, y, r, col } = node;
        const isSelected = selectedRef.current === c.id;
        const isHovered = hoveredRef.current === c.id;

        // Soft ambient halo ring
        ctx.beginPath();
        ctx.arc(x, y, r * 1.25, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${col.r}, ${col.g}, ${col.b}, 0.08)`;
        ctx.fill();

        // Pulsing sonar ring if panic >= 35%
        if (c.panic_pct >= 35) {
          const pulseR = r + ((frame * 0.6) % 24);
          const pAlpha = Math.max(0, 0.5 * (1 - (pulseR - r) / 24));
          ctx.beginPath();
          ctx.arc(x, y, pulseR, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(${col.r}, ${col.g}, ${col.b}, ${pAlpha.toFixed(2)})`;
          ctx.lineWidth = 1.1;
          ctx.stroke();
        }

        // Precision obsidian core
        ctx.beginPath();
        ctx.arc(x, y, r * 0.68, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(4, 7, 15, 0.92)";
        ctx.fill();
        ctx.lineWidth = isSelected || isHovered ? 2.0 : 1.2;
        ctx.strokeStyle = isSelected ? "#ffffff" : col.hex;
        ctx.stroke();

        // Crisp center percentage
        ctx.fillStyle = "#f8fafc";
        ctx.font = "700 12px ui-monospace, SFMono-Regular, Menlo, monospace";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(`${Math.round(c.panic_pct)}%`, x, y);
      }
    };

    rafId = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, []);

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

      {/* Crisp DOM-rendered floating cluster labels showing REAL panic % (not saturated 100% exposure!) */}
      {clusters.map((c) => {
        const leftPct = 12 + (c.x / 100) * 76;
        const topPct = 14 + (c.y / 100) * 72;
        const isSelected = selectedClusterId === c.id;
        const shortName = c.label[lang].split(" / ")[0];
        const panicVal = Math.round(c.panic_pct);
        return (
          <button
            key={c.id}
            onClick={() => onSelectCluster(c)}
            style={{ left: `${leftPct}%`, top: `${topPct}%` }}
            className="pointer-events-auto absolute -translate-x-1/2 translate-y-6 whitespace-nowrap rounded-full border border-white/12 bg-[#050812]/88 px-2.5 py-0.5 text-[11px] font-medium text-slate-200 backdrop-blur-md transition hover:border-cyan-400/60 hover:text-white"
          >
            <span className={isSelected ? "text-cyan-300" : ""}>{shortName}</span>
            <span
              className={`ml-1.5 font-mono text-[10px] font-semibold ${
                panicVal >= 45 ? "text-rose-300" : panicVal >= 22 ? "text-amber-300" : "text-emerald-300"
              }`}
            >
              {lang === "zh" ? `恐慌 ${panicVal}%` : `${panicVal}%`}
            </span>
          </button>
        );
      })}

      {/* Live Multi-Stage Simulation Mission-Control HUD Overlay when running */}
      {loading && (
        <div className="absolute inset-0 z-20 flex flex-col items-center justify-center bg-[#03060e]/82 px-6 backdrop-blur-md">
          <div className="w-full max-w-md space-y-3 rounded-2xl border border-cyan-400/35 bg-[#060b18]/95 p-4 shadow-[0_0_40px_rgba(34,211,238,0.18)]">
            <div className="flex items-center justify-between text-xs">
              <span className="flex items-center gap-2 font-semibold text-cyan-300">
                <span className="h-2 w-2 animate-ping rounded-full bg-cyan-400" />
                {lang === "zh" ? "Vertex AI Gemini 3.5 实时推演中" : "Vertex AI Gemini 3.5 Live Run"}
              </span>
              <span className="font-mono text-[11px] tabular-nums text-slate-300">
                {elapsedSec.toFixed(1)}s · {Math.max(5, Math.round(progressPct))}%
              </span>
            </div>

            <div className="h-2 w-full overflow-hidden rounded-full bg-white/10">
              <div
                className="h-full rounded-full bg-gradient-to-r from-cyan-400 to-emerald-400 transition-all duration-300"
                style={{ width: `${Math.max(6, Math.min(100, progressPct))}%` }}
              />
            </div>

            <p className="text-[11px] leading-relaxed text-slate-200">
              {progressText ||
                (lang === "zh"
                  ? "正在连接云端智能体集群与 60 万边 CSR 社交图谱..."
                  : "Connecting to Vertex AI Council & 600k-edge CSR Social Graph...")}
            </p>

            <div className="grid grid-cols-5 gap-1 pt-0.5 text-center font-mono text-[9px]">
              {[
                { s: 1, zh: "①话柄扫描", en: "1.Agent0" },
                { s: 2, zh: "②策略蒸馏", en: "2.Policy" },
                { s: 3, zh: "③大V辩论", en: "3.Debate" },
                { s: 4, zh: "④CSR传染", en: "4.CSR 50k" },
                { s: 5, zh: "⑤草根唤醒", en: "5.#ID LLM" },
              ].map((st) => {
                const done = progressStage > st.s;
                const active = progressStage === st.s;
                return (
                  <div
                    key={st.s}
                    className={`rounded-md border py-1 ${
                      done
                        ? "border-emerald-400/40 bg-emerald-400/15 text-emerald-300"
                        : active
                        ? "border-cyan-400 bg-cyan-400/20 font-semibold text-cyan-200"
                        : "border-white/10 bg-white/[0.03] text-slate-500"
                    }`}
                  >
                    {lang === "zh" ? st.zh : st.en}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Top-Left Live Field Badge */}
      <div className="pointer-events-none absolute left-4 top-3.5 flex items-center gap-2.5">
        <span className="relative flex h-2 w-2">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-cyan-400 opacity-75" />
          <span className="relative inline-flex h-2 w-2 rounded-full bg-cyan-400" />
        </span>
        <span className="text-xs font-medium tracking-wide text-slate-200">
          {lang === "zh"
            ? `${populationSize.toLocaleString()} 个体 · ${(totalEdges ?? populationSize * 12).toLocaleString()} CSR 社交边 · 64 微画像`
            : `${populationSize.toLocaleString()} Agents · ${(totalEdges ?? populationSize * 12).toLocaleString()} CSR Edges · 64 Personas`}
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
