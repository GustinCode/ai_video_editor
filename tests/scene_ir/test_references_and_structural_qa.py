import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config.social_presets import get_preset
from main import load_video_brief
from skills.impeccable_director import generate_storyboard
from video_pipeline.converter import convert_storyboard_to_scene_ir
from video_pipeline.reference_analyzer import analyze_references
from video_pipeline.renderers.remotion_adapter import RemotionAdapter
from video_pipeline.scene_ir.assets import AssetManifest
from video_pipeline.storyboard_models import StoryboardPlan
from video_pipeline.structural_review import review_storyboard_and_scene_ir

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ReferencesAndCommercialExampleTests(unittest.TestCase):
    def test_inclusion_assets_and_inspiration_references_are_never_confused(self) -> None:
        brief_path = PROJECT_ROOT / "examples" / "brief_commercial_120s.json"
        brief = load_video_brief(brief_path)

        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GEMINI_API_KEY", None)
            refs = analyze_references(
                raw_references=brief["references"],
                base_dir=brief_path.parent,
                enable_multimodal=True,  # Sem chave configurada -> não deve quebrar nem alegar análise!
            )

        self.assertEqual(len(refs), 5)
        for r in refs:
            self.assertFalse(r.multimodal_analyzed)
            self.assertEqual(r.analysis_provider, "local_deterministic")

        include_ids = {r.ref_id for r in refs if r.usage == "include"}
        inspiration_ids = {r.ref_id for r in refs if r.usage == "inspiration"}
        self.assertEqual(include_ids, {"ref_workstation", "ref_components", "ref_bench", "ref_logo"})
        self.assertEqual(inspiration_ids, {"ref_moodboard_blue"})

        preset = get_preset(brief["ratio"])
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            sb = generate_storyboard(
                topic=brief["topic"],
                preset=preset,
                fps=30,
                output_json_path=tmp / "storyboard.json",
                duration_override=brief["duration_sec"],
                brief=brief,
                template=brief["template"],
                references=refs,
            )
            plan = StoryboardPlan.from_dict(sb["storyboard_plan"])

            # Verifica que o moodboard de inspiração influenciou o storyboard, mas JAMAIS entrou em included_asset_refs
            all_included_in_scenes = {
                aid for s in plan.scenes for aid in s.included_asset_refs
            }
            all_influenced_ids = {
                inf.ref_id for s in plan.scenes for inf in s.reference_influences
            }
            self.assertTrue({"ref_workstation", "ref_components", "ref_bench"}.issubset(all_included_in_scenes))
            self.assertNotIn("ref_moodboard_blue", all_included_in_scenes)
            self.assertIn("ref_moodboard_blue", all_influenced_ids)

            # Simula timings pós-TTS de ~120s para validar Scene IR + Structural Review completos
            per_beat_sec = round(120.0 / len(sb["beats"]), 2)
            cursor = 0.0
            timed_beats = []
            for idx, b in enumerate(sb["beats"]):
                end = 120.0 if idx == len(sb["beats"]) - 1 else round(cursor + per_beat_sec, 2)
                timed_beats.append({**b, "startSec": cursor, "endSec": end, "durationSec": round(end - cursor, 2)})
                cursor = end

            manifest = AssetManifest()
            manifest.register_included_references(refs)
            manifest_ids = {a.asset_id for a in manifest.list_records()}
            self.assertNotIn("ref_moodboard_blue", manifest_ids)

            scene_ir = convert_storyboard_to_scene_ir(
                storyboard=sb,
                timings_data={"total_duration_sec": 120.0, "beats": timed_beats},
                captions=[],
                asset_manifest=manifest,
                audio_asset_id=None,
                manim_asset_id=None,
            )
            adapter = RemotionAdapter()
            compiled = adapter.compile(scene_ir, verify_files_exist=True)
            props = adapter.build_render_payload(compiled, run_id="comm120")

            self.assertEqual(props["totalFrames"], 3600)
            self.assertEqual(props["preset"]["width"], 1920)
            self.assertEqual(props["preset"]["height"], 1080)
            self.assertIn("brandLogoFileName", props)

            review = review_storyboard_and_scene_ir(
                plan=plan,
                preset=preset,
                scene_ir=scene_ir,
                allow_extended_duration=True,
            )
            self.assertTrue(review["passed"], f"Falha na revisão estrutural 120s: {review['issues']}")
            self.assertGreaterEqual(review["scene_diversity"]["unique_count"], 6)


if __name__ == "__main__":
    unittest.main()
