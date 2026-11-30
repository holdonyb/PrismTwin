"use client";

import React from "react";
import { KeyRound, X } from "lucide-react";
import { BYOKConfig, Lang } from "@/types/prismtwin";

interface BYOKDrawerProps {
  open: boolean;
  onClose: () => void;
  config: BYOKConfig;
  onChange: (next: BYOKConfig) => void;
  lang: Lang;
}

const PRESETS = [
  { label: "DeepSeek V4.1 / Chat", base_url: "https://api.deepseek.com/v1", model: "deepseek-chat" },
  { label: "OpenAI Compatible", base_url: "https://api.openai.com/v1", model: "gpt-4o-mini" },
  { label: "Local Ollama", base_url: "http://localhost:11434/v1", model: "qwen2.5:7b" },
];

export function BYOKDrawer({ open, onClose, config, onChange, lang }: BYOKDrawerProps) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-sm">
      <div className="flex h-full w-full max-w-md flex-col border-l border-slate-800 bg-[#0b1120] p-5 shadow-2xl">
        <div className="mb-4 flex items-center justify-between border-b border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold text-white">
              {lang === "zh" ? "BYOK 大模型接入配置（仅本地浏览器保存）" : "BYOK LLM Configuration (Browser Local Only)"}
            </h2>
          </div>
          <button onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white">
            <X className="h-4 w-4" />
          </button>
        </div>

        <p className="mb-4 text-xs leading-relaxed text-slate-400">
          {lang === "zh"
            ? "未填写 Key 时，引擎以零成本确定性行为策略极速运行；接入兼容 OpenAI 接口的 Key 后，将实时生成 Tier-1 KOL 发言并支持自由追问任意群体。Key 仅存于当前浏览器，绝不写入服务器数据库。"
            : "Without an API key, PrismTwin runs in zero-cost deterministic fast mode. Enable BYOK to synthesize live Tier-1 KOL discourse and free-form agent interrogation. Keys stay in browser storage and are never persisted server-side."}
        </p>

        <label className="mb-4 flex cursor-pointer items-center justify-between rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2.5 text-xs">
          <span className="font-medium text-slate-200">
            {lang === "zh" ? "启用 BYOK 混合大模型推理" : "Enable BYOK Hybrid LLM Mode"}
          </span>
          <input
            type="checkbox"
            checked={config.enabled}
            onChange={(e) => onChange({ ...config, enabled: e.target.checked })}
            className="h-4 w-4 accent-cyan-400"
          />
        </label>

        <div className="mb-4">
          <div className="mb-1.5 text-[11px] font-medium text-slate-400">
            {lang === "zh" ? "快速预设" : "Quick Presets"}
          </div>
          <div className="flex flex-wrap gap-1.5">
            {PRESETS.map((p) => (
              <button
                key={p.label}
                onClick={() => onChange({ ...config, base_url: p.base_url, model: p.model })}
                className="rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1 text-[11px] text-slate-300 hover:border-cyan-500/50"
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-3 text-xs">
          <div>
            <label className="mb-1 block text-slate-300">Base URL</label>
            <input
              type="text"
              value={config.base_url}
              onChange={(e) => onChange({ ...config, base_url: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-slate-300">Model</label>
            <input
              type="text"
              value={config.model}
              onChange={(e) => onChange({ ...config, model: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-slate-300">API Key</label>
            <input
              type="password"
              placeholder="sk-..."
              value={config.api_key}
              onChange={(e) => onChange({ ...config, api_key: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
            />
          </div>
        </div>

        <div className="mt-auto pt-4">
          <button
            onClick={onClose}
            className="w-full rounded-lg bg-cyan-500 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
          >
            {lang === "zh" ? "保存并关闭" : "Save & Close"}
          </button>
        </div>
      </div>
    </div>
  );
}
