"""Fault-tolerant async Vertex AI & BYOK Structured JSON Client with ADC auth and telemetry."""

from __future__ import annotations

import asyncio
import json
import os
import re
import threading
import time
from typing import TypeVar

import google.auth
from google.auth.transport.requests import Request as GoogleAuthRequest
import httpx
from pydantic import BaseModel

from prismtwin.models import AgentTraceEntry, BYOKConfig

T = TypeVar("T", bound=BaseModel)

# Default verified live on GCP project-98b66056-6645-40ae-b9e (2026-12-02: Gemini 3.5 series on global)
DEFAULT_VERTEX_PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT", "project-98b66056-6645-40ae-b9e")
DEFAULT_VERTEX_LOCATION = os.environ.get("VERTEX_LOCATION", "global")
DEFAULT_INTERPRETER_MODEL = os.environ.get("VERTEX_INTERPRETER_MODEL", "gemini-3.5-flash")
DEFAULT_COUNCIL_MODEL = os.environ.get("VERTEX_COUNCIL_MODEL", "gemini-3.5-flash")
DEFAULT_LITE_MODEL = os.environ.get("VERTEX_LITE_MODEL", "gemini-3.5-flash-lite")

# Approximate blended USD per 1M tokens (2026 Flash tier)
_INPUT_COST_PER_M = 0.30
_OUTPUT_COST_PER_M = 1.20


def _extract_json_object(raw: str) -> str:
    """Safely strip markdown fences or extra prose around a JSON object."""
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


class StructuredLLMClient:
    """
    Production Agent Harness LLM Gateway:
    - Primary: GCP Vertex AI via Application Default Credentials (Cloud Run native IAM, zero keys)
    - Override: User BYOK OpenAI-compatible endpoint (DeepSeek / OpenAI / Ollama)
    - Built-in retries, timeout guardrails, Pydantic schema validation, and per-call trace telemetry.
    """

    def __init__(
        self,
        project_id: str = DEFAULT_VERTEX_PROJECT,
        location: str = DEFAULT_VERTEX_LOCATION,
    ) -> None:
        self.project_id = project_id
        self.location = location
        self._creds = None
        self._cred_lock = threading.Lock()
        self._adc_checked = False
        self._adc_available = False
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(18.0, connect=6.0),
            limits=httpx.Limits(max_connections=32, max_keepalive_connections=16),
        )

    def _get_vertex_token_sync(self) -> str | None:
        with self._cred_lock:
            if not self._adc_checked:
                self._adc_checked = True
                try:
                    creds, detected_project = google.auth.default(
                        scopes=["https://www.googleapis.com/auth/cloud-platform"]
                    )
                    self._creds = creds
                    if detected_project and not os.environ.get("GOOGLE_CLOUD_PROJECT"):
                        self.project_id = detected_project
                    self._adc_available = True
                except Exception:
                    self._adc_available = False
                    return None

            if not self._adc_available or self._creds is None:
                return None

            try:
                if not self._creds.valid or self._creds.expired:
                    self._creds.refresh(GoogleAuthRequest())
                return str(self._creds.token)
            except Exception:
                return None

    async def get_vertex_token(self) -> str | None:
        return await asyncio.to_thread(self._get_vertex_token_sync)

    def vertex_enabled(self) -> bool:
        if os.environ.get("PRISMTWIN_DISABLE_VERTEX", "").lower() in ("1", "true", "yes"):
            return False
        return True

    async def generate_structured(
        self,
        *,
        step: str,
        agent_id: str,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        model: str = DEFAULT_COUNCIL_MODEL,
        temperature: float = 0.45,
        max_output_tokens: int = 900,
        byok: BYOKConfig | None = None,
    ) -> tuple[T | None, AgentTraceEntry]:
        t0 = time.perf_counter()

        # Route 1: User BYOK OpenAI-compatible override
        if byok and byok.enabled and byok.api_key.strip():
            parsed, trace = await self._call_byok(
                step=step,
                agent_id=agent_id,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_model=response_model,
                byok=byok,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
                t0=t0,
            )
            if parsed is not None:
                return parsed, trace

        # Route 2: GCP Vertex AI via ADC (zero-key native Cloud Run)
        if self.vertex_enabled():
            token = await self.get_vertex_token()
            if token:
                parsed, trace = await self._call_vertex(
                    step=step,
                    agent_id=agent_id,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    response_model=response_model,
                    model=model,
                    token=token,
                    temperature=temperature,
                    max_output_tokens=max_output_tokens,
                    t0=t0,
                )
                if parsed is not None:
                    return parsed, trace
                return None, trace

        elapsed = int((time.perf_counter() - t0) * 1000)
        return None, AgentTraceEntry(
            step=step,
            agent_id=agent_id,
            provider="heuristic_fallback",
            model="deterministic_policy",
            latency_ms=elapsed,
            note="No active Vertex ADC or BYOK key",
        )

    async def _call_vertex(
        self,
        *,
        step: str,
        agent_id: str,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        model: str,
        token: str,
        temperature: float,
        max_output_tokens: int,
        t0: float,
    ) -> tuple[T | None, AgentTraceEntry]:
        host = (
            "https://aiplatform.googleapis.com"
            if self.location == "global"
            else f"https://{self.location}-aiplatform.googleapis.com"
        )
        url = f"{host}/v1/projects/{self.project_id}/locations/{self.location}/publishers/google/models/{model}:generateContent"

        schema_hint = json.dumps(response_model.model_json_schema(), ensure_ascii=False)
        gen_config: dict = {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens,
            "responseMimeType": "application/json",
        }
        # Disable slow hidden thinking tokens on Gemini 2.5 / 3 / 3.5 Flash for <1.2s structured JSON latency
        if "flash" in model:
            gen_config["thinkingConfig"] = {"thinkingBudget": 0}

        payload = {
            "systemInstruction": {
                "parts": [
                    {
                        "text": (
                            f"{system_prompt}\n\n"
                            "CRITICAL: Output ONLY a single valid JSON object conforming strictly to this JSON Schema:\n"
                            f"{schema_hint}"
                        )
                    }
                ]
            },
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": gen_config,
        }
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

        last_err = ""
        for attempt in range(2):
            try:
                resp = await self._client.post(url, headers=headers, json=payload)
                if resp.status_code in (429, 500, 503) and attempt == 0:
                    await asyncio.sleep(0.5)
                    continue
                resp.raise_for_status()
                data = resp.json()
                raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
                cleaned = _extract_json_object(raw_text)
                parsed = response_model.model_validate_json(cleaned)

                usage = data.get("usageMetadata", {})
                p_tok = int(usage.get("promptTokenCount", 0))
                o_tok = int(usage.get("candidatesTokenCount", 0))
                cost = round((p_tok * _INPUT_COST_PER_M + o_tok * _OUTPUT_COST_PER_M) / 1_000_000.0, 6)
                elapsed = int((time.perf_counter() - t0) * 1000)

                return parsed, AgentTraceEntry(
                    step=step,
                    agent_id=agent_id,
                    provider="vertex_ai",
                    model=f"{model}@{self.location}",
                    latency_ms=elapsed,
                    prompt_tokens=p_tok,
                    output_tokens=o_tok,
                    estimated_cost_usd=cost,
                )
            except Exception as exc:
                last_err = f"{type(exc).__name__}: {str(exc)[:120]}"

        elapsed = int((time.perf_counter() - t0) * 1000)
        return None, AgentTraceEntry(
            step=step,
            agent_id=agent_id,
            provider="heuristic_fallback",
            model=model,
            latency_ms=elapsed,
            note=f"Vertex fallback: {last_err}",
        )

    async def _call_byok(
        self,
        *,
        step: str,
        agent_id: str,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        byok: BYOKConfig,
        temperature: float,
        max_output_tokens: int,
        t0: float,
    ) -> tuple[T | None, AgentTraceEntry]:
        url = byok.base_url.rstrip("/") + "/chat/completions"
        schema_hint = json.dumps(response_model.model_json_schema(), ensure_ascii=False)
        headers = {
            "Authorization": f"Bearer {byok.api_key.strip()}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": byok.model,
            "temperature": temperature,
            "max_tokens": max_output_tokens,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": f"{system_prompt}\nOutput ONLY valid JSON matching:\n{schema_hint}",
                },
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            resp = await self._client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            raw_text = data["choices"][0]["message"]["content"]
            parsed = response_model.model_validate_json(_extract_json_object(raw_text))
            usage = data.get("usage", {})
            p_tok = int(usage.get("prompt_tokens", 0))
            o_tok = int(usage.get("completion_tokens", 0))
            cost = round((p_tok * 0.40 + o_tok * 1.40) / 1_000_000.0, 6)
            elapsed = int((time.perf_counter() - t0) * 1000)
            return parsed, AgentTraceEntry(
                step=step,
                agent_id=agent_id,
                provider="byok",
                model=byok.model,
                latency_ms=elapsed,
                prompt_tokens=p_tok,
                output_tokens=o_tok,
                estimated_cost_usd=cost,
            )
        except Exception as exc:
            elapsed = int((time.perf_counter() - t0) * 1000)
            return None, AgentTraceEntry(
                step=step,
                agent_id=agent_id,
                provider="heuristic_fallback",
                model=byok.model,
                latency_ms=elapsed,
                note=f"BYOK fallback: {str(exc)[:100]}",
            )


_SHARED_CLIENT: StructuredLLMClient | None = None


def get_llm_client() -> StructuredLLMClient:
    global _SHARED_CLIENT
    if _SHARED_CLIENT is None:
        _SHARED_CLIENT = StructuredLLMClient()
    return _SHARED_CLIENT
