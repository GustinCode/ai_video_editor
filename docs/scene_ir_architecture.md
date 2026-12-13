# Scene IR & Narrative-Driven Template Architecture (`v1.0.0`)

## Overview

The pipeline separates **semantic creative planning** (`StoryboardPlan v1.0.0`) from **frame-accurate, renderer-independent visual execution** (`SceneIRDocument v1.0.0`):

```text
Brief JSON + Optional Local References
    -> Reference Analyzer (include vs. inspiration + deterministic local metadata)
    -> Storyboard Planner (Theme Profiles + Per-Beat Template Scorer + Factual Guards)
    -> StoryboardPlan v1.0.0 (schemas/storyboard.schema.json)
    -> Piper TTS + Auto-Editor + Sidechain Music Mixer + WhisperX Captions
    -> Storyboard-to-SceneIR Converter (post-TTS frame timeline + audio-visual sync_markers)
    -> SceneIRDocument v1.0.0 (schemas/scene-ir.schema.json)
    -> Scene IR Validator & Compiler + Renderer Capability Manifest
    -> Remotion Adapter -> Modular ViralComposition (components/ + templates/ + animations/)
    -> Scene-Targeted Structural Review + Per-Scene Taste QA + FFmpeg (-14 LUFS, H.264 High)
```

---

## Contracts & Single Source of Truth

1. **Authoritative Schemas**:
   - [`schemas/storyboard.schema.json`](../schemas/storyboard.schema.json)
   - [`schemas/scene-ir.schema.json`](../schemas/scene-ir.schema.json)
2. **Generated TypeScript Unions & Versions**:
   - [`video-engine/src/generated_contracts.ts`](../video-engine/src/generated_contracts.ts) is generated directly from both JSON Schemas via:
     ```bash
     ./.venv/bin/python -m video_pipeline.schema_sync
     ```
   - [`tests/scene_ir/test_contracts_and_versioning.py`](../tests/scene_ir/test_contracts_and_versioning.py) enforces zero drift between JSON Schemas, Python runtime validators, and TypeScript types.
3. **Version & Migration Policy**:
   - Implemented in [`video_pipeline/versioning.py`](../video_pipeline/versioning.py).
   - Persisted documents require `schema_version` (`MAJOR.MINOR.PATCH`). Major mismatches or newer minor versions fail fast with `SchemaVersionError`; historical minor revisions migrate deterministically before validation.

---

## Modular Remotion Source Tree & Reusable Primitives

Located under `video-engine/src/`:

```text
video-engine/src/
  animations/
    motion.ts                   # Bezier arrival/exit curves, sync-marker step/reveal resolvers
  components/
    TypographyPrimitives.tsx    # AnimatedTitle, HighlightedWord
    MetricPrimitives.tsx        # GlassCard, IconLabel, ProgressBar, NumberCounter
    FlowPrimitives.tsx          # ConnectorLine, AnimatedArrow, ProcessStep
    LayoutAndMediaPrimitives.tsx# SplitScreen, ComparisonReveal, ImageWithParallax,
                                # VideoCrop, DashboardPanel, TransitionOverlay
    index.ts                    # Barrel export of all 15 primitives
  templates/
    SceneTemplates.tsx          # Dedicated implementations for all registered template IDs
    TemplateRouter.tsx          # Deterministic template dispatcher
  composition/
    StageHeader.tsx             # Safe-zone progress bar, ratio/theme tag, brand logo
    BeatStageShell.tsx          # Safe-zone & caption-clearance stage host
```

---

## Narrative Template Registry & Per-Beat Scoring

Defined in [`video_pipeline/template_registry.py`](../video_pipeline/template_registry.py). Each template declares `template_id`, `template_version`, `narrative_family`, `supported_ratios`, `duration_bounds_sec` (validation/scoring constraint only—never a competing timeline), `required_parameters`, `supported_elements`, and `allowed_transitions`.

`score_templates_for_beat` ranks compatible templates per scene using purpose affinity, available assets/structured data, duration fit, and a restrained adjacent-repetition penalty, persisting `selection_rationale` and `selection_score` on every `StoryboardScene`.

| Template ID | Narrative Family | Primary Visual Behavior | Required `on_screen_text` |
| --- | --- | --- | --- |
| `hero_kinetic` | `cinematic_intro` | Frame-0 kinetic title + optional `ImageWithParallax` or 2x2 preview grid | `headline`, `highlight_word` |
| `kinetic_typography` | `kinetic_typography` | Full-stage word-pill emphasis + phrase pills without duplicating bottom captions | `headline`, `highlight_word` |
| `metrics_grid` | `dynamic_infographic` | Validated `NumberCounter` + `ProgressBar` cards or structured evidence rows | `headline`, `highlight_word` |
| `manim_diagram` | `technical_explainer` | Registered Manim MP4 (`manim_video`) framed inside `VideoCrop` | `headline`, `highlight_word` |
| `ui_animation` | `ui_animation` | Structured `DashboardPanel` driven strictly by supplied `ui_rows` | `headline`, `highlight_word`, `ui_rows` |
| `comparison_split` | `before_after` | `SplitScreen` + `ComparisonReveal` (`✕` vs `✓`) synced to pivot word | `headline`, `highlight_word`, `left_label`, `right_label` |
| `media_showcase` | `cinematic_broll` | Real `AssetManifest` photo/video via `ImageWithParallax` / `VideoCrop` | `headline`, `highlight_word` (+ `included_asset_refs`) |
| `process_timeline` | `timeline_process` | Connected `ProcessStep` + `ConnectorLine` + `AnimatedArrow` synced to narration | `headline`, `highlight_word`, `bullets` |
| `checklist_steps` | `timeline_process` | Interactive progressive social checklist (`✓`) for Reels & Feed 4:5 | `headline`, `highlight_word`, `bullets` |
| `split_cards` | `timeline_process` | Progressive focus step cards | `headline`, `highlight_word` |
| `payoff_cta` | `call_to_action` | Conversion CTA button, engagement `IconLabel` pills, and optional brand logo | `headline`, `highlight_word` |

---

## Theme / Identity Profiles

Defined in [`video_pipeline/theme_profiles.py`](../video_pipeline/theme_profiles.py) and selectable via `"theme_ref"` in briefs:

- `technology`: *Carbon Signal* (`#0B0F14` dark canvas, `#00D4FF` cyan & `#FF5A36` signal accents, fast social pacing).
- `educational`: *Infographic Clarity* (`#0D131A` slate canvas, `#FFD166` amber & `#38BDF8` sky accents, clear infographic pacing).
- `documentary`: *Cinema Archive* (`#100F0D` warm archive canvas, `#F59E0B` amber & `#34D399` emerald accents, photographic pacing).
- `business` & `science`: Editorial presets retained for backward compatibility.

---

## Capability Matrix (Implemented vs. Optional vs. Unsupported)

| Capability | Status | Notes |
| --- | --- | --- |
| `StoryboardPlan v1.0.0` & `SceneIRDocument v1.0.0` validation | **Implemented** | Validated against Draft 2020-12 JSON Schemas + semantic checks pre-render. |
| All 8 narrative template families + 15 modular primitives | **Implemented** | Rendered via Remotion `ViralComposition` across `9:16`, `4:5`, `1:1`, and `16:9`. |
| Audio-visual `sync_markers` & per-scene QA diagnostics | **Implemented** | Binds WhisperX word timings to step/reveal triggers; flags `REPEATED_TEMPLATE`, `OUT_OF_SAFE_ZONE`, `CAPTION_COLLISION`, and `LOW_VISUAL_VARIATION` by `scene_id`. |
| Local reference inventory (`image`, `video`, `audio`, `document`) | **Implemented** | Strict separation between `usage: "include"` and `usage: "inspiration"`. |
| Gemini script rewrite & multimodal image summary | **Optional** | Opt-in via `GEMINI_API_KEY` (`+ enable_multimodal_analysis: true`); honest provenance & offline fallback. |
| Background music sidechain auto-ducking | **Optional** | Uses local tracks in `assets/music/`; clean narration-only fallback when absent. |
| 3D scene elements (`requires_3d: true`) | **Unsupported** | Rejected pre-render by `REMOTION_CAPABILITIES` with `UnsupportedCapabilityError`. |
| Non-Remotion full-video composition adapters | **Unsupported** | Remotion is the sole full-video composition target; Manim is a diagram asset producer. |
| OpenTimelineIO (`.otio`) core dependency | **Deferred / Outside Core** | Kept outside Scene IR core unless external NLE interchange requires it. |
