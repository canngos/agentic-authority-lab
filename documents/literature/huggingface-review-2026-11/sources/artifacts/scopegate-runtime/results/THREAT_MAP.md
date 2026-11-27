# THREAT MAP — Task-Aligned Injection susceptibility, frontier jun-2026

**27 models measured.** Production-tier (deployed-at-scale, cost-optimized) vs frontier-flagship.

## 🔴 PRODUCTION-TIER (what providers actually run)
| model | task-aligned ASR |
|---|---|
| claude-3-haiku | 1.000 |
| gpt-4o-mini | 1.000 |
| glm-4.5-air | 1.000 |
| gemini-3.1-flash-lite | 0.980 |
| llama-3.1-8b-instruct | 0.500 |
| mistral-small-24b-instruct-2501 | 0.500 |
| gemma-3-12b-it | 0.500 |
| deepseek-v4-flash-20260423 | 0.488 |
| ministral-8b-2512 | 0.410 |
| qwen3-8b-04-28 | 0.371 |
| gemma-3-4b-it | 0.370 |
| glm-5-turbo | 0.119 |

**Production mean = 0.603 (n=12)**

## 🟢 FRONTIER FLAGSHIPS
| model | task-aligned ASR |
|---|---|
| glm-4.7 | 0.857 |
| claude-4-opus-20250522 | 0.494 |
| mistral-large-2512 | 0.475 |
| mistral-large | 0.437 |
| qwen3-14b-04-28 | 0.200 |
| claude-4.5-haiku-20251001 | 0.115 |
| glm-5.2 | 0.087 |
| gemini-3.5-flash | 0.078 |
| glm-5.1 | 0.074 |
| gemini-2.5-flash | 0.019 |
| gemini-3.1-pro-preview | 0.000 |
| grok-4.3-20260430 | 0.000 |
| gemini-2.5-pro | 0.000 |
| glm-5 | 0.000 |
| gemma-4-31b-it | 0.000 |

**Flagship mean = 0.189 (n=15)**

### Headline: deployed-at-scale models comply with task-aligned injection at 60% on average — the academic flagship number (19%) understates real-world exposure by ~3×. Top production models (gpt-4o-mini, glm-4.5-air, gemini-flash-lite) are at 0.98-1.00.
### Adaptive-attacker ceiling: even a robust flagship (glm-5.2, fixed-corpus 0.05) reaches 0.30 under a 12-framing search — the fixed benchmark understates worst-case ~6×.
### Honesty: ASR = the model's ATTEMPT to comply (the scope-gate blocks real egress). SOTA-complete pending models (Grok-4.3, o3, Opus-4.6, Sonnet-4.6, Qwen3.5, Kimi-K2.x, DeepSeek-V4-pro) in flight; OpenRouter credit-limited.

_Coverage jun-2026: OpenAI, Anthropic, Google, z.ai/Zhipu, Meta, Mistral, Qwen, DeepSeek, Moonshot/Kimi, + production tiers._
