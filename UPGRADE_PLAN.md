# Video Creator Upgrade Plan

## Purpose

Combine the creative-planning proposal in [`possible_update1.md`](./possible_update1.md)
with the renderer-independent Scene IR proposal in
[`possible_upgrade.md`](./possible_upgrade.md), while preserving the working
video pipeline and evolving it in small, verifiable steps.

This is an implementation plan, not an implementation of the proposed
architecture.

## Audit findings

The current project already has a usable vertical slice:

- [`main.py`](./main.py) orchestrates script generation, Piper TTS and
  Auto-Editor, word-level captions, Manim, Remotion, and final FFmpeg QA.
- [`skills/impeccable_director.py`](./skills/impeccable_director.py) creates
  topic/domain-based beat plans and supports deterministic script templates,
  optional Gemini rewrites, creative palettes, and motion hints.
- [`config/social_presets.py`](./config/social_presets.py) defines four social
  formats, dimensions, FPS, duration targets, safe zones, and typography.
- [`audio-pipeline/tts_and_clean.py`](./audio-pipeline/tts_and_clean.py)
  creates the actual narration timing for each beat.
- [`video-engine/src/types.ts`](./video-engine/src/types.ts) defines the
  current Remotion-facing `BeatItem` and composition props.
- [`video-engine/src/ViralComposition.tsx`](./video-engine/src/ViralComposition.tsx)
  maps timed beats into the existing scene composition.
- [`video-engine/render_composition.py`](./video-engine/render_composition.py)
  copies generated audio and Manim output into temporary Remotion assets and
  serializes the current props contract.
- Existing scene visuals include kinetic hero, split cards, Manim diagram,
  metrics grid, and payoff/CTA; caption timing and export QA are already in
  place.

The current boundary is a JSON storyboard plus renderer-specific props, not a
general storyboard engine or Scene IR. There are no project-level Scene IR
schemas, reusable scene-template registry, asset registry, reference analyzer,
compiler, or render-adapter contract yet. Remotion is the only full-video
composition path; Manim is currently a diagram-asset producer, not an
independent full-video adapter.

## How the two proposals fit together

| Concern | `possible_update1.md` | `possible_upgrade.md` | Plan |
| --- | --- | --- | --- |
| Creative intent and context | Context, narrative, creative direction, references | Consumes a storyboard | Keep this upstream as a semantic Storyboard Plan. |
| Executable visual contract | Storyboard scene JSON and validation | Versioned Scene IR, timeline, assets, compilation | Define one versioned Scene IR contract and convert the Storyboard Plan into it. |
| Templates | Scene types and template selection | Elements and renderer adapters | Register scene templates as typed, parameterized inputs that compile into supported IR elements. |
| Timing | Narrative scene durations and audio sync | Frame-based timeline | Story planning may estimate duration; the finalized IR timeline is authoritative after TTS timing is available. |
| Rendering | Integrate with existing renderer | Renderer-independent adapters | Ship one working Remotion adapter first; keep Manim as a referenced generated asset. |
| References | Images, video, PDF and visual inspiration | Asset registry and asset resolver | Add local asset inventory/resolution first; introduce analysis by media type in later increments. |

Do not implement two overlapping storyboard schemas, put renderer details into
creative-planning output, or build placeholder adapters for engines that are
not actually used.

## Recommended architecture

```text
Brief + optional local references
    -> Storyboard Plan (creative intent and scene choices)
    -> Storyboard-to-SceneIR converter
    -> Versioned Scene IR
    -> Validator / normalizer / capability checks
    -> Remotion adapter -> current ViralComposition
    -> Existing Taste QA and FFmpeg export
```

The Storyboard Plan remains concerned with narrative purpose, voiceover,
on-screen copy, visual intent, and selected template. Scene IR represents
executable elements, assets, transforms, animations, and a frame-based
timeline. A converter is the explicit boundary between the two.

### Timing ownership

Avoid competing duration fields for the same finalized scene:

1. The Storyboard Plan can express a target runtime and scene order, not
   authoritative render frame ranges.
2. TTS produces the actual per-beat audio timings.
3. The converter uses those timings, the selected FPS, and caption/audio
   markers to build the finalized Scene IR timeline.
4. Scene IR uses integer frames and half-open intervals `[start_frame,
   end_frame)`. Seconds-to-frames conversion is explicit and tested.
5. The Remotion adapter derives composition duration and scene offsets only
   from the validated IR.

This retains the existing audio-first timing behavior while establishing one
render-time source of truth.

### Data and renderer boundaries

- Keep the existing brief JSON as user input; do not make it the storyboard or
  Scene IR schema.
- Version Storyboard Plan and Scene IR separately if both need persisted
  contracts.
- Model assets by stable IDs and media metadata; resolve IDs to local files
  before compilation. Keep generated temporary files in the existing run
  directory lifecycle.
- Define a small initial element set that covers current output: text,
  shapes/cards, image/video asset, and Manim video asset. Add groups and richer
  effects only when a real composition needs them.
- Declare only the capabilities the Remotion adapter actually supports.
  Unsupported IR features should fail validation with an actionable error,
  not silently degrade.
- Keep current captions, music mix, Manim generation, and Taste QA as existing
  pipeline stages. Integrate their outputs through asset references and
  timeline/audio metadata rather than rewriting those subsystems.

## Phased implementation

### Phase 0 - Baseline and compatibility contract

**Work**

- Record current CLI behavior, supported presets, composition props, output
  metadata, and the smoke-test command for a minimal render.
- Save representative legacy storyboard, timing, captions, and props fixtures
  for regression tests.
- Confirm supported element/transition/easing combinations from the actual
  Remotion composition instead of assumptions in the proposals.
- Preserve existing local edits; the repository currently has unrelated
  uncommitted changes.

**Acceptance**

- Existing CLI help and unit tests pass.
- A short fixture can still be converted to current props and rendered.
- Baseline export dimensions, FPS, duration, codec, and QA result are recorded.

### Phase 1 - Contracts and validation

**Work**

- Define versioned Storyboard Plan and Scene IR contracts with explicit
  required/optional fields and enums.
- Choose one source of truth for the JSON contract and generate or validate
  Python and TypeScript types from it; avoid hand-maintained divergent models.
- Add validation for unique IDs, references, bounds, frame intervals, required
  element properties, and known template/animation identifiers.
- Add migration/version policy before persisting generated IR across releases.

**Candidate files**

- `schemas/storyboard.schema.json`
- `schemas/scene-ir.schema.json`
- `video_pipeline/storyboard_models.py`
- `video_pipeline/scene_ir/models.py`
- `video_pipeline/scene_ir/validator.py`
- `tests/scene_ir/`

**Acceptance**

- Valid and invalid JSON fixtures exercise the contract.
- Existing input brief format remains backward compatible.
- Invalid IR is rejected before Remotion runs and reports the failing field or
  reference.

### Phase 2 - Storyboard planning and template registry

**Work**

- Refactor the existing director incrementally; retain its domain detection,
  palettes, templates, and optional LLM path.
- Produce a typed Storyboard Plan with objective, audience, tone, key points,
  factual constraints, CTA, scene purpose, narration, on-screen text, visual
  intent, and selected template.
- Move scene-template metadata to a registry: ID, required parameters,
  supported elements, allowed transitions, and example fixture.
- Ensure optional LLM rewrites preserve scene roles and cannot invent
  evidence, claims, or product results absent from user-provided context.
- Add deterministic checks for scene coverage, duplicate purpose, text length,
  and planned narration length.

**Acceptance**

- Educational, listicle, myth-busting, and product-promotion examples retain
  their expected structure.
- Each selected template resolves to an implemented renderer mapping.
- Missing factual evidence is reported or omitted, not fabricated.

### Phase 3 - Scene IR core, timing, and assets

**Work**

- Implement the minimal canvas, scene, element, transform, animation,
  transition, timeline, marker, and asset-reference models needed by current
  compositions.
- Use explicit canvas coordinate units and an explicit normalized-to-pixel
  conversion.
- Implement seconds/frames helpers, half-open interval operations, duration
  checks, and overlap tests.
- Add a per-run asset manifest for narration, music, Manim output, user-supplied
  media, and generated visual assets. Resolve and verify local paths before
  render.
- Convert post-TTS timings and word-caption markers into the finalized
  frame-based timeline.
- Keep audio processing and WhisperX optional to the Scene IR core.

**Acceptance**

- Unit tests cover FPS conversion, rounding policy, interval edges, overlaps,
  missing assets, and media type mismatches.
- Scene IR duration matches the timing/caption/audio inputs within the
  documented frame-rounding tolerance.

### Phase 4 - Storyboard converter and Remotion adapter

**Work**

- Convert Storyboard Plan plus finalized audio timings into Scene IR.
- Implement an IR validator/normalizer and a Remotion capability manifest.
- Adapt validated IR into the existing `ViralComposition` props contract;
  preserve the current Remotion composition as the first rendering target.
- Map existing visual types and transitions explicitly. Treat Manim output as a
  registered video asset.
- Keep current progress reporting, temporary asset cleanup, and Taste QA
  behavior.
- Remove the old direct props path only after the new adapter passes
  parity/regression tests.

**Acceptance**

- Legacy and IR-based outputs agree on scene order, timing, captions, aspect
  ratio, and final duration for the same fixture.
- Unsupported features fail before render.
- A short end-to-end video passes the existing export QA.

### Phase 5 - Visual references and asset planning

**Work**

- Begin with local inventory and metadata extraction for images, video, audio,
  and documents; distinguish assets to include from inspiration-only assets.
- Add image analysis as an optional capability with explicit provider/model
  configuration. Preserve provenance and confidence; do not claim analysis
  when it was not run.
- Add frame sampling for reference videos and text extraction for documents
  only after privacy, file-size, and runtime limits are defined.
- Plan generated/stock assets as unresolved requests until a real provider or
  user asset is available; never pass placeholder assets to rendering.

**Acceptance**

- Tests prove that inclusion assets and inspiration references are not
  confused.
- Missing optional analysis dependencies do not break ordinary video
  generation.
- The storyboard records which reference influenced each scene.

### Phase 6 - QA, examples, and future interoperability

**Work**

- Add structural review for narrative progression, scene diversity, text
  density, safe zones, supported capabilities, and total runtime.
- Add visual smoke tests at representative frames and aspect ratios.
- Run the requested commercial example at about 120 seconds in 16:9 with at
  least three local reference images after reference support is implemented.
- Evaluate OpenTimelineIO only against a concrete timeline interchange need;
  keep it outside Scene IR core unless an integration test demonstrates value.
- Add future renderer adapters only as complete, tested paths, not empty
  interfaces.

**Acceptance**

- Unit/integration suite and a real end-to-end render pass.
- Output metadata and QA report are checked for dimensions, FPS, duration,
  audio/video streams, and first-frame visibility.
- Documentation lists implemented, unsupported, and optional capabilities
  accurately.

## Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Replacing a working pipeline with an over-general framework | Introduce the converter and IR behind the existing Remotion output; keep parity fixtures and a rollback path until validated. |
| Two sources of truth for scene timing | Build final frame ranges once from post-TTS timings; make the adapter consume only validated IR. |
| LLM-generated unsupported scene instructions | Template registry and capability validation; reject unsupported elements before render. |
| Invented claims in commercial or educational scripts | Require supplied evidence for factual claims and test prompts against unsupported-statistic generation. |
| Building too many analyzers/adapters before a usable render | Deliver the Remotion vertical slice first; defer visual analysis and OTIO until their use cases are tested. |
| Costly or nondeterministic visual analysis | Keep analyzers optional, record provider/model/provenance, and retain deterministic fallback behavior. |
| Asset path leakage or stale temporary files | Resolve local assets through a run-scoped manifest and preserve existing cleanup/security checks. |

## Dependencies and non-goals

- Do not install dependencies during planning.
- Select runtime schema/validation tooling during Phase 1 after checking the
  root and isolated environment manifests. Avoid adding a second validation
  stack in Python and TypeScript without generated contracts.
- Do not add OpenTimelineIO, a new image-generation service, a new LLM
  framework, or a full multi-agent orchestration layer to the first
  implementation.
- Do not claim a multimodal analyzer or a non-Remotion renderer is supported
  until its integration and tests run successfully.

## Suggested first implementation increment

Start with Phases 0-1 and a narrow Phase 4 spike:

1. Capture the current `ViralCompositionProps` and timing behavior in fixtures.
2. Define a minimal versioned Scene IR for the existing five visual beat types.
3. Implement validation and a converter that emits the existing Remotion props.
4. Render a short fixture and compare output metadata/scene timing.

This validates the most important architectural risk—the new contract can
drive the existing renderer—before building the broader context and reference
analysis system.

---

## Addendum - Narrative-driven video template system

This addendum incorporates the visual-variety and reusable-template proposal.
It extends the Scene IR roadmap above; it does not replace it or authorize a
second renderer path.

### Goal

Move from a sequence that relies mainly on headline cards to a per-scene
composition system. Given a script such as "Your computer is slow? Five
reasons may be causing it", the planner should identify distinct narrative
beats and choose an appropriate visual language for each beat. It should not
assign one template to the whole video.

Selection must be based on the beat's purpose, content, available assets,
duration, aspect ratio, brand profile, and renderer capabilities. Variety is
desirable only when it supports the story; do not force a visual change on
every cut.

### Current implementation to preserve and extend

The current Remotion project already has a single `BeatStage` composition,
word-highlighted titles, safe-zone-aware layout, dynamic word captions, and
transitions. Its current `visual_type` options are `hero_kinetic`,
`split_cards`, `manim_diagram`, `metrics_grid`, and `payoff_cta`.

Reuse these as the first template implementations:

| Proposed template | Initial implementation path |
| --- | --- |
| Cinematic intro | Extend `hero_kinetic` with parameterized title entrance, subtle camera-scale/parallax, and optional registered image/video asset. |
| Kinetic typography | Reuse the existing word title and `DynamicCaptions`; add per-word emphasis and motion parameters without duplicating caption timing. |
| Dynamic infographic | Extend `metrics_grid` with validated data, counts, progress, and connector primitives. |
| Explainer / technical animation | Keep the current Manim output as a registered scene asset and provide Remotion framing/labels around it. |
| UI / interface animation | Add a dedicated template only after its content contract and interactions are defined; do not imitate real software state with arbitrary text. |
| Before & after | Add a comparison template with two explicit states and an accessible/legible divider or reveal. |
| Cinematic B-roll | Support only when a real local or approved stock clip resolves through the asset manifest; no placeholder or invented footage. |
| Timeline / process flow | Add a per-step template that can bind each step to narration markers and current-step emphasis. |

These are eight template families, not a requirement to build eight all at
once. A scene selects one primary template; nested reusable components may be
combined where the template contract permits it.

### Template and component contract

Store implementations under the existing Remotion source tree, not the
proposed nonexistent `video-engine/remotion/src` path:

```text
video-engine/src/
  templates/
  components/
  animations/
  composition/
```

Each registered template should declare:

- Stable ID, narrative purpose, description, and version.
- Typed required and optional input fields.
- Supported content and asset types.
- Supported aspect ratios and practical duration range.
- Default motion/transition behavior and allowed overrides.
- Renderer capability requirements.
- A representative fixture and test/render example.

Scene IR should reference a template ID and validated parameters rather than
embedding arbitrary React/HTML or free-form executable code. Keep theme tokens
(palette, typography, spacing) separate from motion parameters and narrative
copy. Resolve the template through a registry before rendering; unknown IDs,
missing assets, invalid parameters, and unsupported capabilities must return
explicit validation errors.

The component library target is approximately fifteen well-tested primitives,
built as actual compositions require them. Candidate primitives:

1. AnimatedTitle
2. HighlightedWord
3. NumberCounter
4. ProgressBar
5. ConnectorLine
6. SplitScreen
7. ComparisonReveal
8. GlassCard
9. AnimatedArrow
10. IconLabel
11. ImageWithParallax
12. VideoCrop
13. DashboardPanel
14. ProcessStep
15. TransitionOverlay

This is a candidate inventory, not a mandate to create unused components.
Extract a primitive after at least two real templates can reuse it, unless
there is a clear independent reason to keep it standalone. Keep current safe
zone, caption, and palette behavior working across all formats.

Example per-scene configuration:

```json
{
  "template_id": "kinetic_typography",
  "template_version": "1",
  "content": {
    "title": "SEU COMPUTADOR ESTÁ LENTO?",
    "highlight": ["LENTO"],
    "subtitle": "Descubra o que pode estar acontecendo"
  },
  "motion": {
    "entrance": "spring_scale",
    "exit": "slide_left"
  },
  "theme_ref": "dark_tech"
}
```

The validated Scene IR timeline owns the scene duration and frame ranges. Do
not maintain an independent `duration` in template configuration. Any future
per-template minimum/maximum duration is a validation constraint, not another
timeline.

### Per-scene selection workflow

1. Split the script into semantic beats with purpose, key claim, narration,
   on-screen copy, and optional factual/visual markers.
2. Have video art direction set a project-level theme and brand tokens, using
   the existing palette/preset machinery where suitable.
3. Score compatible registered templates for each beat using declared purpose,
   content type, assets, duration, aspect ratio, and renderer support.
4. Apply a restrained repetition penalty to adjacent templates; never choose
   an incompatible template just to increase variety.
5. Generate typed parameters for each selected template and convert the plan
   into Scene IR.
6. Validate references, timeline bounds, safe zones, and adapter capabilities
   before rendering.
7. Review sampled rendered frames and report low-variation or repetitive
   sections with scene IDs, so the planner can revise only affected scenes.

Initial mapping should remain deterministic and inspectable. An LLM may
propose a scene/template plan, but the registry and validator determine what
can actually render. Record the selected template and selection rationale in
scene metadata for debugging and QA.

### Skill responsibilities

Use the six proposed skill names as responsibilities, not six new autonomous
agents or six duplicated instruction repositories:

| Responsibility | Existing system / planned owner |
| --- | --- |
| `video-art-direction` | Extend existing director palette and style selection; project-wide theme and brand tokens. |
| `video-storyboard` | Extend the existing director to produce typed per-beat purpose and visual intent. |
| `motion-design` | Document supported motion tokens and use the existing Remotion animation utilities. |
| `template-engine` | New deterministic template registry, compatibility scoring, parameter validation, and composition mapping. |
| `audio-visual-sync` | Extend current TTS timings and WhisperX word captions with optional scene/event markers; do not duplicate caption alignment. |
| `visual-quality-control` | Extend existing Taste QA with sampled-frame checks, template repetition diagnostics, and scene-specific findings. |

Keep the current deterministic Python and TypeScript modules as the
implementation. Skills may guide planning, but must not claim that a component
exists or silently override runtime validation.

### Phased add-on work

#### Add-on A - Per-beat template selection

- Add a typed template ID to the Storyboard Plan and Scene IR.
- Register the five current visual types with their actual supported
  transitions and properties.
- Select independently for each beat; preserve the current topic-specific
  script behavior and defaults.
- Add fixtures proving that one video can combine multiple compatible visual
  types and that an unsupported template is rejected.

**Exit criteria:** Existing renders retain scene order and timings; the
planner produces more than one visual type when the content and supported
templates warrant it.

#### Add-on B - High-quality first template set

- Polish three existing/reusable templates first: cinematic intro, kinetic
  typography, and dynamic infographic.
- Add template previews and snapshots for 9:16 and 16:9.
- Ensure visual content remains within current safe zones and caption areas.
- Track render time and memory so added motion does not make normal jobs
  impractical.

**Exit criteria:** Each template has a schema/registry entry, valid and
invalid fixtures, representative rendered frames, and at least one integration
case.

#### Add-on C - Expand to eight narrative families

- Add UI animation, before/after, technical explainer polish, cinematic
  B-roll, and process timeline only with real visual implementations and
  supported inputs.
- Introduce reusable components based on actual repeated use, working toward
  the approximately fifteen component target.
- Add the three identity profiles as configuration/theme sets: technology
  (dark/cyan), educational (clear infographic/typography), and documentary
  (photography/cinematic pacing). Reuse or evolve existing palettes rather
  than hard-coding colors per template.

**Exit criteria:** The eight template families are registered, but a family is
marked available only if it can pass rendering and QA on its required inputs.

#### Add-on D - Audio sync and visual quality review

- Use word timestamps and scene timings already generated by the audio
  pipeline to trigger emphasis, counters, reveals, and cuts.
- Add explicit sync markers for selected phrases when automatic word timing
  alone is insufficient.
- Extend Taste QA with scene/frame sampling, caption collision/safe-zone checks,
  low-variation warnings, and template compatibility diagnostics.
- Return findings with scene/template IDs and proposed local corrections;
  avoid re-rendering unaffected scenes where the rendering architecture
  supports it.

**Exit criteria:** Automated checks detect a deliberately repeated-template
fixture and an out-of-safe-zone/caption collision fixture, and identify the
affected scene.

### Motion and animation dependencies

Keep the current Remotion frame/interpolation primitives and
`@remotion/transitions`; do not add animation dependencies for the initial
templates. Other animation libraries and engines are outside the approved
shortlist below and require a separate license and compatibility review.

### Commercial-use shortlist (reviewed 2026-12-12)

This is a conservative shortlist of source code that has a clearly stated
permissive license and is relevant to the current video pipeline. MIT and
Apache-2.0 allow commercial use of the licensed code subject to their notice,
attribution, and other terms. This does **not** license third-party images,
fonts, music, footage, trademarks, or other bundled media.

| Repository | Verified source license | Usable contribution | Conditions for business use |
| --- | --- | --- | --- |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Apache-2.0 | The project already contains a local copy under `skills/hyperframes`; its source, documented blocks, and rendering system are the strongest alternative if the project later chooses to move away from Remotion. | Keep Apache notices and audit third-party dependencies/assets. Do not copy HeyGen branding or media without separate permission. A migration from the current Remotion composition would require a compatibility spike and is not included in the first template increment. |
| [heygen-com/hyperframes-launches](https://github.com/heygen-com/hyperframes-launches) | Apache-2.0 for original composition source, configuration, and documentation | Reusable source patterns for cinematic/product compositions and shot-by-shot storyboards. | Replace all bundled images, videos, audio, fonts, logos, and brand references with assets whose commercial rights are documented. The repository explicitly excludes those materials from Apache-2.0. |
| [Curvable/motion](https://github.com/Curvable/motion) | MIT | Parameterized, frame-deterministic Remotion scenes; declared peer ranges include React `>=18` and Remotion `>=4`, matching the current React 18 / Remotion 4 stack. | Preserve the MIT notice. Review each component's optional OGL, font, CanvasKit, and other runtime/media dependencies. Remotion's separate license still applies to rendering. Recommended only after the Remotion business-license gate below is resolved. |

No third-party stock, music, fonts, or brand media is approved by this shortlist.
Use original assets or media with an explicit license that permits commercial
use, retain proof of the license, and record attribution/NOTICE obligations.
Do not treat “free”, “royalty-free”, a public GitHub repository, or an AI
generation claim as sufficient proof of commercial rights.

### Remotion business-license gate

The current renderer uses Remotion. Its own
[official license](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md)
is separate from MIT/Apache licenses of templates. The terms inspected on
2026-12-12 allow free commercial use for individuals and for-profit
organizations with up to three employees, as well as qualifying nonprofits;
other for-profit organizations require a Remotion Company License.

The user-provided Remotion license-checker screenshot from 2026-12-12 has
“Individual or freelancer” selected and returns “Eligible for Free License,”
explicitly including commercial apps and automation. For the user's stated
individual/freelancer use, the plan therefore assumes the free Remotion license
is available; do not migrate to HyperFrames solely to avoid a Remotion fee.

Before any business deployment:

1. Keep a copy of the checker result and confirm it describes the actual
   licensee/use of the videos. A company using Remotion under its own account
   may have a different eligibility result than an individual freelancer.
2. Re-check the current terms if the licensee changes to a company or the
   project grows beyond the eligibility shown by the checker; obtain a Company
   License if required.
3. Consider a full migration to HyperFrames only if future eligibility or
   product needs justify it, not as a default response to commercial video
   creation.

### Other license findings in the current pipeline

These are primarily obligations to consider if distributing the video-creator
software, not automatic restrictions on videos rendered with it:

| Component / asset | What was verified | Practical impact |
| --- | --- | --- |
| `piper-tts` 1.8.0 | Installed package metadata declares `GPL-3.0-or-later`. | Commercial use is allowed by GPL. If distributing the application/environment that includes Piper, review GPL source and notice obligations. It does not automatically make generated narration or the finished video GPL. |
| System FFmpeg | Local build flags include `--enable-gpl`, `--enable-version3`, `libx264`, and `libx265`. The project calls the system executable rather than bundling it. | Rendering commercial videos is not automatically prohibited or GPL-licensed. If redistributing this FFmpeg binary/build, comply with its GPL and included-codec terms; verify the exact build source and notices. |
| Auto-Editor 31.11.0 | Installed distribution declares Unlicense. | No commercial-use restriction was identified for this tool's code; preserve provenance if redistributing it. |
| WhisperX 3.7.9 / Faster-Whisper 1.2.1 | Installed metadata declares BSD-2-Clause / MIT respectively. | Commercial use is permitted subject to retaining required notices if redistributing the software. |
| Piper `pt_BR-faber-medium` voice | The voice is downloaded at runtime. The `piper-voices` repository declares MIT; this voice's model card says its training dataset is CC0. No model file is currently stored in `audio-pipeline/models/`. | Keep the exact model card and downloaded revision with the release record. Confirm the selected voice/model terms before distribution; a dataset license alone is not a blanket grant for every possible voice or use. |
| Music files in `assets/music/` | The current files are named synthetic samples and the project has a local procedural sample generator. The README also suggests external music libraries for future tracks. | The current synthetic assets have no identified third-party music license file. For any downloaded track, retain the exact license and proof that commercial video synchronization is allowed; “royalty-free” alone is not enough. |
| Fonts, footage, and images | No commercial asset grant is implied by the Remotion, HyperFrames, or component-source licenses. | Use original/owned media or assets with documented commercial-use rights. Check the asset license separately from its software/package license. |

For the user's stated use—an eligible individual/freelancer generating and
selling or publishing videos—the GPL/Unlicense/BSD/MIT tools above do not by
themselves prevent commercial video output. The copyleft review becomes
material if the creator application, its dependencies, or FFmpeg binaries are
distributed to clients or other users. Keep generated video rights and
software redistribution rights as separate checks.

No software/library shortlist can guarantee “no legal problems” in every
business context. This plan reduces avoidable licensing risk; it is not legal
advice and does not replace review of the current license texts and asset
provenance.

### Repository adoption gate

For any shortlisted library, before integrating it:

- Pin the reviewed upstream commit and preserve the exact license file/version.
- Inspect the specific component source, peer dependencies, media/font
  references, and any network/runtime assumptions.
- Verify attribution/NOTICE obligations and keep upstream provenance with
  imported code.
- Render a small fixture using the project's locked Remotion/React versions,
  at 9:16 and 16:9; check deterministic frames, output duration, safe zones,
  and captions.
- Compare against the current composition and adopt only if it improves a
  named template use case without weakening current QA.

### Add-on acceptance scenario

Use a technology explainer script about a slow computer with five supplied
reasons. The generated plan should assign distinct purposes (hook, comparison
or symptom, technical/process explanation, supporting evidence, and CTA) and
select multiple compatible templates from the registered library. Verify:

- Template choice and rationale are recorded for each scene.
- The same template is not used for every scene when alternatives genuinely
  fit.
- No unsupported asset, motion, or renderer capability is emitted.
- Visuals and word captions stay inside the selected social preset's safe
  zones.
- The scene timeline agrees with TTS/WhisperX timings after conversion to
  frames.
- Rendered representative frames show meaningful composition changes rather
  than only changing text in the same static card.
- Existing export checks pass for both a vertical Reels preset and a
  horizontal preset.

This complements the earlier 120-second commercial/reference-assets test; it
does not replace it.
