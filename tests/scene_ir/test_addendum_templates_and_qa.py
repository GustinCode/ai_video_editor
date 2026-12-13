import copy
import json
import tempfile
import unittest
from pathlib import Path

from config.social_presets import get_preset
from main import load_video_brief
from skills.impeccable_director import generate_storyboard
from video_pipeline.converter import convert_storyboard_to_scene_ir
from video_pipeline.renderers.remotion_adapter import RemotionAdapter
from video_pipeline.storyboard_models import StoryboardPlan
from video_pipeline.structural_review import review_storyboard_and_scene_ir
from video_pipeline.template_registry import (
    SCENE_TEMPLATE_REGISTRY,
    score_templates_for_beat,
    validate_scene_against_template,
)
from video_pipeline.theme_profiles import THEME_PROFILES, resolve_theme_profile

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class AddendumTemplatesAndQaTests(unittest.TestCase):
    def test_all_eight_narrative_families_and_three_theme_profiles_are_registered(self) -> None:
        families = {spec.narrative_family for spec in SCENE_TEMPLATE_REGISTRY.values()}
        expected_eight = {
            "cinematic_intro",
            "kinetic_typography",
            "dynamic_infographic",
            "technical_explainer",
            "ui_animation",
            "before_after",
            "cinematic_broll",
            "timeline_process",
        }
        self.assertTrue(expected_eight.issubset(families), f"Famílias ausentes: {expected_eight - families}")

        for theme_id in ("technology", "educational", "documentary"):
            self.assertIn(theme_id, THEME_PROFILES)
            prof = resolve_theme_profile(theme_id)
            self.assertEqual(prof.theme_id, theme_id)

    def test_ui_animation_valid_and_invalid_fixtures(self) -> None:
        valid_ui_scene = {
            "id": "ui_1",
            "template_id": "ui_animation",
            "transition_out": "blur_swap",
            "on_screen_text": {
                "headline": "PROCESSOS EM SEGUNDO PLANO",
                "highlight_word": "PROCESSOS",
                "ui_rows": [{"label": "Boot Apps", "status": "ALTO", "severity": "warn"}],
            },
        }
        self.assertEqual(validate_scene_against_template(valid_ui_scene), [])

        invalid_ui_scene = copy.deepcopy(valid_ui_scene)
        invalid_ui_scene["on_screen_text"].pop("ui_rows")
        errs = validate_scene_against_template(invalid_ui_scene)
        self.assertTrue(any("ui_rows" in e for e in errs))

    def test_compatibility_scoring_applies_adjacent_repetition_penalty(self) -> None:
        ranked_fresh = score_templates_for_beat(
            purpose="process",
            aspect_ratio="9:16",
            estimated_duration_sec=6.0,
            has_included_media=False,
            has_bullets=True,
            preferred_template_id="process_timeline",
            previous_template_id=None,
        )
        ranked_repeated = score_templates_for_beat(
            purpose="process",
            aspect_ratio="9:16",
            estimated_duration_sec=6.0,
            has_included_media=False,
            has_bullets=True,
            preferred_template_id="process_timeline",
            previous_template_id="process_timeline",
        )
        fresh_score = next(r["score"] for r in ranked_fresh if r["template_id"] == "process_timeline")
        rep_score = next(r["score"] for r in ranked_repeated if r["template_id"] == "process_timeline")
        self.assertLess(rep_score, fresh_score)

    def test_repeated_template_fixture_is_detected_with_scene_id(self) -> None:
        preset = get_preset("9:16")
        brief_path = PROJECT_ROOT / "examples" / "brief_slow_pc_5_reasons.json"
        brief = load_video_brief(brief_path)

        with tempfile.TemporaryDirectory() as tmp_dir:
            sb = generate_storyboard(
                topic=brief["topic"],
                preset=preset,
                fps=30,
                output_json_path=Path(tmp_dir) / "sb.json",
                brief=brief,
                template="diagnostic_reasons",
            )
            plan_dict = copy.deepcopy(sb["storyboard_plan"])
            # Força deliberadamente 3 cenas seguidas com split_cards (cenas 1, 2 e 3 -> índice 1, 2, 3)
            for idx in (1, 2, 3):
                plan_dict["scenes"][idx]["template_id"] = "split_cards"
            plan = StoryboardPlan.from_dict(plan_dict)

            report = review_storyboard_and_scene_ir(plan=plan, preset=preset)
            self.assertFalse(report["passed"])
            rep_findings = [f for f in report["findings"] if f["code"] == "REPEATED_TEMPLATE"]
            self.assertGreaterEqual(len(rep_findings), 1)
            self.assertEqual(rep_findings[0]["scene_id"], plan_dict["scenes"][3]["id"])
            self.assertIn("Substituir template_id", rep_findings[0]["proposed_fix"])

    def test_safe_zone_and_caption_collision_fixtures_are_detected_with_scene_id(self) -> None:
        preset = get_preset("9:16")
        brief_path = PROJECT_ROOT / "examples" / "brief_slow_pc_5_reasons.json"
        brief = load_video_brief(brief_path)

        with tempfile.TemporaryDirectory() as tmp_dir:
            sb = generate_storyboard(
                topic=brief["topic"],
                preset=preset,
                fps=30,
                output_json_path=Path(tmp_dir) / "sb.json",
                brief=brief,
                template="diagnostic_reasons",
            )
            t_beats = [
                {**b, "startSec": i * 5.0, "endSec": (i + 1) * 5.0, "durationSec": 5.0}
                for i, b in enumerate(sb["beats"])
            ]
            captions = [
                {"text": "Primeiro", "startMs": 5200, "endMs": 5600, "timestampMs": 5400, "confidence": 0.99},
                {"text": " disco", "startMs": 7400, "endMs": 7900, "timestampMs": 7650, "confidence": 0.99},
            ]
            scene_ir = convert_storyboard_to_scene_ir(
                storyboard=sb,
                timings_data={"total_duration_sec": len(t_beats) * 5.0, "beats": t_beats},
                captions=captions,
                audio_asset_id=None,
                manim_asset_id=None,
            )
            plan = StoryboardPlan.from_dict(sb["storyboard_plan"])

            # 1. Baseline limpo deve passar sem colisões
            clean_report = review_storyboard_and_scene_ir(plan=plan, preset=preset, scene_ir=scene_ir)
            self.assertTrue(clean_report["passed"], f"Baseline falhou: {clean_report['issues']}")

            # 2. Força invasão da margem superior da Safe Zone na cena 'reason_1_ui'
            bad_sz_ir = copy.deepcopy(scene_ir)
            bad_sz_ir.scenes[1].elements[0].transform.y = 40.0  # Acima de safe_zones.top=250
            sz_report = review_storyboard_and_scene_ir(plan=plan, preset=preset, scene_ir=bad_sz_ir)
            self.assertFalse(sz_report["passed"])
            sz_findings = [f for f in sz_report["findings"] if f["code"] == "OUT_OF_SAFE_ZONE"]
            self.assertEqual(len(sz_findings), 1)
            self.assertEqual(sz_findings[0]["scene_id"], "reason_1_ui")

            # 3. Força colisão com a faixa inferior reservada às legendas dinâmicas na cena 'reason_3_thermal'
            # content_box y=250, height=1290 -> bottom=1540; faixa de legenda inicia em y=1389.
            # stage_elem inicia em y=546; com height=920 termina em y=1466 (dentro da safe zone <=1540, mas colidindo com legendas >1389!)
            bad_cap_ir = copy.deepcopy(scene_ir)
            bad_cap_ir.scenes[2].elements[1].transform.height = 920.0
            cap_report = review_storyboard_and_scene_ir(plan=plan, preset=preset, scene_ir=bad_cap_ir)
            self.assertFalse(cap_report["passed"])
            cap_findings = [f for f in cap_report["findings"] if f["code"] == "CAPTION_COLLISION"]
            self.assertEqual(len(cap_findings), 1)
            self.assertEqual(cap_findings[0]["scene_id"], "reason_3_thermal")

    def test_slow_pc_five_reasons_scenario_in_9x16_and_16x9(self) -> None:
        brief_path = PROJECT_ROOT / "examples" / "brief_slow_pc_5_reasons.json"
        brief = load_video_brief(brief_path)

        for ratio in ("9:16", "16:9"):
            preset = get_preset(ratio)
            with tempfile.TemporaryDirectory() as tmp_dir:
                sb = generate_storyboard(
                    topic=brief["topic"],
                    preset=preset,
                    fps=30,
                    output_json_path=Path(tmp_dir) / f"sb_{preset.file_slug}.json",
                    duration_override=brief["duration_sec"],
                    brief={**brief, "ratio": ratio},
                    template="diagnostic_reasons",
                )
                plan = StoryboardPlan.from_dict(sb["storyboard_plan"])
                self.assertEqual(len(plan.scenes), 6)

                # Cada cena registra template_id, template_version e selection_rationale
                templates = [s.template_id for s in plan.scenes]
                self.assertGreaterEqual(len(set(templates)), 5)
                for s in plan.scenes:
                    self.assertTrue(bool(s.selection_rationale))
                    self.assertTrue(bool(s.template_version))

                t_beats = [
                    {**b, "startSec": i * 6.0, "endSec": (i + 1) * 6.0, "durationSec": 6.0}
                    for i, b in enumerate(sb["beats"])
                ]
                captions = [
                    {"text": "Disco", "startMs": 8200, "endMs": 8600, "timestampMs": 8400, "confidence": 0.99},
                    {"text": "ajuste", "startMs": 20500, "endMs": 20900, "timestampMs": 20700, "confidence": 0.99},
                ]
                scene_ir = convert_storyboard_to_scene_ir(
                    storyboard=sb,
                    timings_data={"total_duration_sec": 36.0, "beats": t_beats},
                    captions=captions,
                    audio_asset_id=None,
                    manim_asset_id=None,
                )
                # Verifica que sync_markers foram gerados e passados ao RemotionAdapter
                scenes_with_sync = [s for s in scene_ir.scenes if s.sync_markers]
                self.assertGreaterEqual(len(scenes_with_sync), 3)

                adapter = RemotionAdapter()
                compiled = adapter.compile(scene_ir, verify_files_exist=False)
                props = adapter.build_render_payload(compiled, run_id=f"pc5_{preset.file_slug}")
                self.assertEqual(props["themeRef"], "technology")
                self.assertTrue(any(b.get("syncMarkers") for b in props["beats"]))

                review = review_storyboard_and_scene_ir(plan=plan, preset=preset, scene_ir=scene_ir)
                self.assertTrue(review["passed"], f"Falha em {ratio}: {review['issues']}")


if __name__ == "__main__":
    unittest.main()
