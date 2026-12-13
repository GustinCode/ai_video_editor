import copy
import json
import unittest
from pathlib import Path

from video_pipeline.converter import convert_storyboard_to_scene_ir
from video_pipeline.json_schema_validator import ContractValidationError
from video_pipeline.schema_sync import verify_contracts_in_sync
from video_pipeline.storyboard_models import validate_storyboard_plan_dict
from video_pipeline.scene_ir.validator import validate_scene_ir_dict
from video_pipeline.versioning import SchemaVersionError, migrate_contract_payload

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


class ContractsAndVersioningTests(unittest.TestCase):
    def setUp(self) -> None:
        self.legacy_sb = json.loads((FIXTURES_DIR / "legacy_storyboard.json").read_text(encoding="utf-8"))
        self.legacy_timings = json.loads((FIXTURES_DIR / "legacy_timings.json").read_text(encoding="utf-8"))
        self.legacy_captions = json.loads((FIXTURES_DIR / "legacy_captions.json").read_text(encoding="utf-8"))

    def test_typescript_contracts_are_in_sync_with_json_schemas(self) -> None:
        status = verify_contracts_in_sync()
        self.assertTrue(status["in_sync"], f"Contratos TS fora de sincronia: {status}")

    def test_valid_scene_ir_passes_and_invalid_ir_reports_exact_field(self) -> None:
        ir_doc = convert_storyboard_to_scene_ir(
            storyboard=self.legacy_sb,
            timings_data=self.legacy_timings,
            captions=self.legacy_captions,
            audio_asset_id=None,
            manim_asset_id=None,
        )
        valid_dict = ir_doc.to_dict()
        validate_scene_ir_dict(valid_dict)

        # Referência de asset inexistente deve falhar com caminho exato antes do Remotion
        bad_ref = copy.deepcopy(valid_dict)
        bad_ref["scenes"][0]["elements"].append(
            {
                "element_id": "broken_img",
                "type": "image",
                "asset_ref": "missing_asset_999",
                "start_frame": 0,
                "end_frame": 30,
                "transform": {
                    "x": 100,
                    "y": 300,
                    "width": 200,
                    "height": 200,
                    "scale_x": 1.0,
                    "scale_y": 1.0,
                    "rotation_deg": 0.0,
                    "opacity": 1.0,
                    "anchor": "top_left",
                    "z_index": 5,
                },
                "props": {},
            }
        )
        with self.assertRaises(ContractValidationError) as ctx:
            validate_scene_ir_dict(bad_ref)
        self.assertIn("missing_asset_999", str(ctx.exception))
        self.assertIn("$.scenes[0].elements", str(ctx.exception))

    def test_duplicate_scene_ids_and_invalid_intervals_are_rejected(self) -> None:
        ir_doc = convert_storyboard_to_scene_ir(
            storyboard=self.legacy_sb,
            timings_data=self.legacy_timings,
            captions=self.legacy_captions,
            audio_asset_id=None,
            manim_asset_id=None,
        )
        bad = ir_doc.to_dict()
        bad["scenes"][1]["scene_id"] = bad["scenes"][0]["scene_id"]
        bad["scenes"][1]["end_frame"] = bad["scenes"][1]["start_frame"]

        with self.assertRaises(ContractValidationError) as ctx:
            validate_scene_ir_dict(bad)
        msg = str(ctx.exception)
        self.assertIn("scene_id", msg)

    def test_version_migration_and_incompatible_major_rejection(self) -> None:
        ir_doc = convert_storyboard_to_scene_ir(
            storyboard=self.legacy_sb,
            timings_data=self.legacy_timings,
            captions=self.legacy_captions,
            audio_asset_id=None,
            manim_asset_id=None,
        )
        old_payload = ir_doc.to_dict()
        old_payload["schema_version"] = "0.9.0"
        migrated = migrate_contract_payload(old_payload, "SceneIRDocument")
        self.assertEqual(migrated["schema_version"], "1.0.0")

        future_major = ir_doc.to_dict()
        future_major["schema_version"] = "2.0.0"
        with self.assertRaises(SchemaVersionError):
            migrate_contract_payload(future_major, "SceneIRDocument")

    def test_invalid_storyboard_plan_rejected(self) -> None:
        invalid_plan = {
            "schema_version": "1.0.0",
            "topic": "Teste",
            "slug": "teste",
            "script_template": "educational",
            "target_platform": "instagram_reels",
            "aspect_ratio": "9:16",
            "fps": 30,
            "target_duration_sec": 20,
            "objective": "Ensinar",
            "audience": "Devs",
            "tone": "Direto",
            "cta": "Salve",
            "creative_direction": {
                "palette": self.legacy_sb["art_direction"]["palette"],
                "visual_language": "editorial",
                "motion_style": "hyperframes",
                "editing_pace": "fast_social",
                "font_display": "Syne",
                "font_body": "Inter",
                "font_mono": "JetBrains Mono",
            },
            # Primeira cena não é hook -> deve falhar
            "scenes": [
                {
                    "id": "s1",
                    "order": 1,
                    "purpose": "context",
                    "template_id": "split_cards",
                    "visual_intent": "Contexto",
                    "narration": "Texto um.",
                    "on_screen_text": {"headline": "CONTEXTO", "highlight_word": "CONTEXTO"},
                    "transition_out": "dip_cut",
                    "entrance_ease": "expo.out",
                    "estimated_duration_sec": 4.0,
                },
                {
                    "id": "s2",
                    "order": 2,
                    "purpose": "payoff",
                    "template_id": "payoff_cta",
                    "visual_intent": "CTA",
                    "narration": "Texto dois.",
                    "on_screen_text": {"headline": "SALVE", "highlight_word": "SALVE"},
                    "transition_out": "colour_flood",
                    "entrance_ease": "expo.out",
                    "estimated_duration_sec": 4.0,
                },
            ],
        }
        with self.assertRaises(ContractValidationError) as ctx:
            validate_storyboard_plan_dict(invalid_plan)
        self.assertIn("primeira cena deve ser 'hook'", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
