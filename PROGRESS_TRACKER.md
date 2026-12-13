# Project Development & Upgrade Progress Tracker

> **Audience:** External AI coding agents and engineers working on `video_editor_ai`.  
> **Reference Plan:** [`UPGRADE_PLAN.md`](./UPGRADE_PLAN.md) (Core Phases 0–6 + Addendum: Narrative-Driven Video Template System)  
> **Architecture Spec:** [`docs/scene_ir_architecture.md`](./docs/scene_ir_architecture.md)  
> **Last Verified:** `2026-12-12` (`30/30` unit & integration tests passing, `tsc --noEmit` clean, all 4 acceptance MP4 exports verified via `ffprobe` and Taste QA)

---

## 1. Executive Status Summary

Both the **Core Architecture Upgrade (Phases 0–6)** and the **Addendum — Narrative-driven video template system (Add-ons A–D)** in [`UPGRADE_PLAN.md`](./UPGRADE_PLAN.md) are **100% implemented, tested, and verified end-to-end**.

| Track | Scope | Status | Completion |
| --- | --- | --- | ---: |
| **Phase 0** | Baseline, CLI compatibility & legacy regression fixtures | **Completed** | 100% |
| **Phase 1** | Versioned JSON Schemas, Python validators & generated TS contracts | **Completed** | 100% |
| **Phase 2** | Typed `StoryboardPlan`, template registry & factual-claim guards | **Completed** | 100% |
| **Phase 3** | Scene IR core models, `[start_frame, end_frame)` timing & `AssetManifest` | **Completed** | 100% |
| **Phase 4** | Storyboard-to-SceneIR converter, `RemotionAdapter` & parity tests | **Completed** | 100% |
| **Phase 5** | Local reference analyzer (`include` vs `inspiration`) & provenance | **Completed** | 100% |
| **Phase 6** | Structural review, multi-frame Taste QA, commercial multi-ref render & docs | **Completed** | 100% |
| **Add-on A** | Per-beat template compatibility scoring, repetition penalty & `selection_rationale` | **Completed** | 100% |
| **Add-on B** | Modular `video-engine/src/{templates,components,animations,composition}` refactor | **Completed** | 100% |
| **Add-on C** | All 8 narrative families, 15 modular primitives & 3 formal theme profiles | **Completed** | 100% |
| **Add-on D** | Audio-visual `sync_markers`, per-scene QA collision/variation diagnostics & 5-reason PC renders (`9:16` + `16:9`) | **Completed** | 100% |

---

## 2. Verified End-to-End Acceptance Renders

All four mandatory acceptance scenarios have been rendered end-to-end through Piper TTS, Auto-Editor, Faster-Whisper/WhisperX, Manim Community, Scene IR v1.0.0, Remotion, and FFmpeg (`H.264 High`, `yuv420p`, `30 FPS`, `AAC 48 kHz` stereo, `-14 LUFS`):

| Scenario & Brief | Exported File | Resolution / Ratio | Duration / Frames | Scene & Template Diversity | QA Result |
| --- | --- | --- | --- | --- | --- |
| **IG/FB Before & After Reels** ([`examples/brief_ig_before_after_reels.json`](./examples/brief_ig_before_after_reels.json)) | `output/2026-12-12_21-12_organizacao-de-rotina-para-quem-trabalha-r_9x16.mp4` | `1080x1920` (`9:16`) | `30.1s` (`901` frames) | `5` scenes, `5` distinct templates | **PASS** (`WCAG 17.19:1`, Frame 0 active, Safe Zones OK) |
| **Addendum 5-Reason Slow PC — Reels** ([`examples/brief_slow_pc_5_reasons.json`](./examples/brief_slow_pc_5_reasons.json)) | `output/2026-12-12_21-35_seu-computador-esta-lento-cinco-motivos-qu_9x16.mp4` | `1080x1920` (`9:16`) | `50.3s` (`1506` frames) | `6` scenes, `6` distinct templates (`kinetic_typography`, `ui_animation`, `manim_diagram`, `comparison_split`, `process_timeline`, `payoff_cta`) | **PASS** (`WCAG 17.19:1`, inter-scene diff `9.15–11.98`) |
| **Addendum 5-Reason Slow PC — Horizontal** ([`examples/brief_slow_pc_5_reasons.json`](./examples/brief_slow_pc_5_reasons.json) `-r 16:9`) | `output/2026-12-12_21-40_seu-computador-esta-lento-cinco-motivos-qu_16x9.mp4` | `1920x1080` (`16:9`) | `50.3s` (`1508` frames) | `6` scenes, `6` distinct templates | **PASS** (`WCAG 17.19:1`, Safe Zones OK) |
| **Phase 6 Commercial Showcase + Local References** ([`examples/brief_commercial_120s.json`](./examples/brief_commercial_120s.json)) | `output/2026-12-12_21-46_manutencao-preventiva-de-computadores-para_16x9.mp4` | `1920x1080` (`16:9`) | `93.3s` (`2797` frames) | `10` scenes, `8` distinct templates (incl. `3` real `media_showcase` photos + brand logo + isolated `inspiration` moodboard) | **PASS** (`WCAG 17.19:1`, inter-scene diff `7.76–12.66`) |

---

## 3. Isolated Environments & Verification Quickstart

> **CRITICAL ENVIRONMENT RULE:** This repository uses **three isolated Python virtual environments** plus a local Node/Remotion workspace so Manim, WhisperX/PyTorch, and the CLI orchestrator never conflict. Always use the matching binary:

- **Root Orchestrator & Scene IR Tests:** `./.venv/bin/python`
- **Audio / Piper TTS / Auto-Editor / Faster-Whisper:** `./audio-pipeline/.venv/bin/python`
- **Manim Community Diagram Engine:** `./manim-scenes/.venv/bin/python`
- **Remotion / TypeScript Engine:** `./video-engine/node_modules/.bin/{tsc,remotion}`

### Essential Verification Commands

```bash
# 1. Run full Python unit & integration test suite (30 tests, ~0.25s)
./.venv/bin/python -m unittest discover -s tests -v

# 2. Typecheck modular Remotion React/TypeScript engine
./video-engine/node_modules/.bin/tsc -p video-engine/tsconfig.json --noEmit

# 3. Regenerate / verify TypeScript contract types from JSON Schemas
./.venv/bin/python -m video_pipeline.schema_sync

# 4. Fast StoryboardPlan + Structural QA check without rendering (--plan-only)
./.venv/bin/python main.py --brief examples/brief_slow_pc_5_reasons.json --plan-only --keep-temp

# 5. Full end-to-end video render
./.venv/bin/python main.py --brief examples/brief_slow_pc_5_reasons.json --ratio 9:16
```

---

## 4. Architecture & File Map

### 4.1 Schemas & Python Pipeline (`schemas/` & `video_pipeline/`)
- [`schemas/storyboard.schema.json`](./schemas/storyboard.schema.json) — Authoritative Draft 2020-12 contract for `StoryboardPlan v1.0.0`.
- [`schemas/scene-ir.schema.json`](./schemas/scene-ir.schema.json) — Authoritative Draft 2020-12 contract for `SceneIRDocument v1.0.0`.
- [`video_pipeline/versioning.py`](./video_pipeline/versioning.py) — SemVer compatibility check & deterministic payload migrations (`0.9.0 -> 1.0.0`).
- [`video_pipeline/json_schema_validator.py`](./video_pipeline/json_schema_validator.py) — Zero-dependency runtime Draft 2020-12 validator.
- [`video_pipeline/schema_sync.py`](./video_pipeline/schema_sync.py) — Generates [`video-engine/src/generated_contracts.ts`](./video-engine/src/generated_contracts.ts) directly from both JSON Schemas.
- [`video_pipeline/theme_profiles.py`](./video_pipeline/theme_profiles.py) — Formal identity profiles (`technology`, `educational`, `documentary`, `business`, `science`).
- [`video_pipeline/template_registry.py`](./video_pipeline/template_registry.py) — 11 registered templates across all 8 narrative families + `payoff_cta`, plus `score_templates_for_beat` and `select_best_template_for_beat`.
- [`video_pipeline/reference_analyzer.py`](./video_pipeline/reference_analyzer.py) — Local metadata extraction (Pillow, `ffprobe`, bounded frame sampling, text/PDF) with strict `include` vs `inspiration` separation and optional provenance-tracked multimodal summary.
- [`video_pipeline/storyboard_models.py`](./video_pipeline/storyboard_models.py) & [`video_pipeline/storyboard_planner.py`](./video_pipeline/storyboard_planner.py) — Typed models, scoring integration, `selection_rationale`, and `verify_no_fabricated_claims` guard.
- [`video_pipeline/scene_ir/timing.py`](./video_pipeline/scene_ir/timing.py) — `[start_frame, end_frame)` intervals, FPS rounding policy, and explicit normalized-to-pixel helpers.
- [`video_pipeline/scene_ir/assets.py`](./video_pipeline/scene_ir/assets.py) — Run-scoped `AssetManifest` with SHA-256 prefix and MIME enforcement.
- [`video_pipeline/scene_ir/models.py`](./video_pipeline/scene_ir/models.py), [`validator.py`](./video_pipeline/scene_ir/validator.py), [`capabilities.py`](./video_pipeline/scene_ir/capabilities.py), [`compiler.py`](./video_pipeline/scene_ir/compiler.py) — Scene IR validation, normalization, and capability enforcement (`REMOTION_CAPABILITIES`).
- [`video_pipeline/converter.py`](./video_pipeline/converter.py) — Post-TTS converter + word-caption `SceneSyncMarker` generator.
- [`video_pipeline/renderers/remotion_adapter.py`](./video_pipeline/renderers/remotion_adapter.py) — Adapts compiled `SceneIRDocument` to `ViralCompositionProps` and stages local assets.
- [`video_pipeline/structural_review.py`](./video_pipeline/structural_review.py) — Pre/post-compilation diagnostics returning `scene_id`-tagged findings (`REPEATED_TEMPLATE`, `LOW_TEMPLATE_DIVERSITY`, `OUT_OF_SAFE_ZONE`, `CAPTION_COLLISION`, `DENSE_HEADLINE`, `UNSUPPORTED_CAPABILITY`) with local `proposed_fix`.

### 4.2 Modular Remotion Video Engine (`video-engine/src/`)
- [`animations/motion.ts`](./video-engine/src/animations/motion.ts) — Bezier arrival/exit curves and `syncMarkers`-driven step/reveal frame resolvers.
- [`components/`](./video-engine/src/components/index.ts) — 15 extracted reusable primitives:
  `AnimatedTitle`, `HighlightedWord`, `NumberCounter`, `ProgressBar`, `ConnectorLine`, `SplitScreen`, `ComparisonReveal`, `GlassCard`, `AnimatedArrow`, `IconLabel`, `ImageWithParallax`, `VideoCrop`, `DashboardPanel`, `ProcessStep`, `TransitionOverlay`.
- [`templates/SceneTemplates.tsx`](./video-engine/src/templates/SceneTemplates.tsx) & [`TemplateRouter.tsx`](./video-engine/src/templates/TemplateRouter.tsx) — Dedicated React implementations for all 11 registered template IDs covering all 8 Addendum narrative families + CTA.
- [`composition/StageHeader.tsx`](./video-engine/src/composition/StageHeader.tsx) & [`BeatStageShell.tsx`](./video-engine/src/composition/BeatStageShell.tsx) — Safe-zone & caption-clearance layout host used by [`ViralComposition.tsx`](./video-engine/src/ViralComposition.tsx).

### 4.3 Automated Test Suite (`tests/`)
- [`tests/test_video_brief.py`](./tests/test_video_brief.py) — Original CLI brief & script template backward-compatibility tests (6 tests).
- [`tests/scene_ir/test_contracts_and_versioning.py`](./tests/scene_ir/test_contracts_and_versioning.py) — Schema validation, SemVer migration, and TS contract sync (5 tests).
- [`tests/scene_ir/test_planner_and_templates.py`](./tests/scene_ir/test_planner_and_templates.py) — Registry-to-Remotion capability coverage, all 7 script templates, and factual-claim guards (4 tests).
- [`tests/scene_ir/test_timing_and_assets.py`](./tests/scene_ir/test_timing_and_assets.py) — FPS conversions, half-open interval overlaps, normalized-to-px, and `AssetManifest` checks (5 tests).
- [`tests/scene_ir/test_converter_and_remotion_adapter.py`](./tests/scene_ir/test_converter_and_remotion_adapter.py) — Legacy vs Scene IR props parity, unsupported 3D rejection, and unresolved placeholder rejection (3 tests).
- [`tests/scene_ir/test_references_and_structural_qa.py`](./tests/scene_ir/test_references_and_structural_qa.py) — `include` vs `inspiration` isolation, offline multimodal fallback honesty, and 120s 16:9 commercial compilation (1 test).
- [`tests/scene_ir/test_addendum_templates_and_qa.py`](./tests/scene_ir/test_addendum_templates_and_qa.py) — All 8 narrative families, 3 theme profiles, `ui_animation` validation, adjacent repetition penalty, negative `REPEATED_TEMPLATE` / `OUT_OF_SAFE_ZONE` / `CAPTION_COLLISION` detection by `scene_id`, and 5-reason slow-PC `9:16` + `16:9` verification (6 tests).

---

## 5. Non-Negotiable Architectural Invariants (Read Before Future Edits)

1. **Single Source of Contracts:** Never hand-edit [`video-engine/src/generated_contracts.ts`](./video-engine/src/generated_contracts.ts). Edit `schemas/*.schema.json` first and run `./.venv/bin/python -m video_pipeline.schema_sync`.
2. **Single Source of Timing:** Post-TTS `beat_timings.json` converted via [`video_pipeline/scene_ir/timing.py`](./video_pipeline/scene_ir/timing.py) is the sole owner of `[start_frame, end_frame)`. Never introduce a competing timeline inside template parameters.
3. **Strict Asset & Provenance Rules:**
   - `usage: "inspiration"` references must never enter `included_asset_refs` or `AssetManifest`.
   - Unresolved/placeholder assets must never be passed to Remotion.
   - Optional LLM/multimodal integrations must record honest provenance and retain deterministic offline execution.
4. **Factual Integrity:** Never fabricate numbers, percentages, testimonials, or arbitrary UI software claims absent from the user brief.
5. **Licensing & Repository Adoption Gate:** Follow [`UPGRADE_PLAN.md` lines 542–608](./UPGRADE_PLAN.md#L542-L608) before adding any third-party motion/template code or changing the licensee context from individual/freelancer to a company >3 employees.

---

## 6. Optional Future Enhancements (Post-Plan)

- **Selective Per-Scene Re-render Cache:** Use `findings[*].scene_id` from `structural_review.py` / `taste_qa.py` to re-plan or re-render individual Remotion `<Sequence>` ranges when experimenting with interactive editing workflows.
- **Optional OpenTimelineIO (`.otio`) Export Adapter:** Add an external interchange exporter outside `video_pipeline/scene_ir/` only if NLE timeline export (DaVinci Resolve / Premiere Pro) is requested.
- **Shortlisted External Motion Components (`Curvable/motion` MIT / `hyperframes` Apache-2.0):** If specific WebGL/CanvasKit effects are needed later, adopt individual components strictly through the Repository Adoption Gate in `UPGRADE_PLAN.md`.
