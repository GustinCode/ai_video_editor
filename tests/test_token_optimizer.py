import base64
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image

from config.social_presets import get_preset
from skills.impeccable_director import _try_llm_script
from video_pipeline.reference_analyzer import analyze_references
from video_pipeline.token_optimizer import (
    build_compact_script_prompt,
    sanitize_and_ground_llm_beats,
)


class TokenOptimizationTests(unittest.TestCase):
    def test_compact_prompt_keeps_relevant_facts_and_omits_reference_metadata(self) -> None:
        long_fact = "fato verificado " * 18 + "preservado por inteiro"
        brief = {
            "proof_points": [long_fact],
            "references": [{"path": "/private/large-reference-file.png"}],
            "brand_colors": ["#112233"],
        }
        beats = [
            {
                "id": "hook",
                "role": "hook",
                "headline": "CUIDE DO COMPUTADOR",
                "narration": "Observe os sinais. " * 12 + "contexto completo.",
            }
        ]

        prompt = build_compact_script_prompt(
            topic="Manutenção de computadores",
            aspect_ratio="9:16",
            target_duration=30,
            template="educational",
            base_beats=beats,
            brief=brief,
        )

        self.assertIn(long_fact, prompt)
        self.assertIn("contexto completo.", prompt)
        self.assertIn("CUIDE DO COMPUTADOR", prompt)
        self.assertNotIn("/private/large-reference-file.png", prompt)
        self.assertNotIn("#112233", prompt)

    def test_llm_rewrite_uses_compact_response_and_reverts_unverified_claims(self) -> None:
        base_beats = [
            {
                "id": "hook",
                "role": "hook",
                "headline": "CUIDE DO COMPUTADOR",
                "highlight_word": "CUIDE",
                "narration": "A manutenção ajuda a observar o estado do equipamento.",
                "visual_type": "hero_kinetic",
            },
            {
                "id": "payoff",
                "role": "payoff",
                "headline": "FAÇA UMA AVALIAÇÃO",
                "highlight_word": "AVALIAÇÃO",
                "narration": "Procure orientação técnica quando necessário.",
                "visual_type": "payoff_cta",
            },
        ]
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps(
                                    [
                                        {
                                            "h": "REDUZA 90% DAS FALHAS",
                                            "w": "FALHAS",
                                            "n": "Reduza 90% das falhas com manutenção.",
                                        },
                                        {
                                            "h": "AVALIAÇÃO TÉCNICA",
                                            "w": "TÉCNICA",
                                            "n": "A avaliação ajuda a entender o estado do equipamento.",
                                        },
                                    ]
                                )
                            }
                        ]
                    }
                }
            ]
        }

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "skills.impeccable_director.requests.post", return_value=response
        ) as post:
            result = _try_llm_script(
                topic="Manutenção de computadores",
                preset=get_preset("9:16"),
                base_beats=base_beats,
                brief={},
                template="educational",
            )

        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(result[0]["narration"], base_beats[0]["narration"])
        self.assertEqual(result[1]["narration"], "A avaliação ajuda a entender o estado do equipamento.")
        self.assertEqual(result[0]["visual_type"], "hero_kinetic")
        payload = post.call_args.kwargs["json"]
        generation_config = payload["generationConfig"]
        self.assertEqual(generation_config["temperature"], 0.2)
        self.assertIn("responseSchema", generation_config)
        self.assertEqual(generation_config["maxOutputTokens"], 180)
        self.assertNotIn("/private/", payload["contents"][0]["parts"][0]["text"])

    def test_scene_count_mismatch_falls_back_to_complete_base(self) -> None:
        base = [{"id": "hook", "headline": "BASE", "narration": "Fato existente."}]

        result, report = sanitize_and_ground_llm_beats(
            base_beats=base,
            llm_items=[],
            allowed_source_texts=["Fato existente."],
        )

        self.assertEqual(result, base)
        self.assertEqual(report["accepted_scenes"], 0)
        self.assertEqual(report["reverted_scenes"][0]["reasons"], ["quantidade de cenas inválida"])

    def test_multimodal_request_downscales_and_keeps_summary(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            image_path = Path(temp_dir) / "reference.png"
            Image.new("RGB", (1600, 900), color="#4c82a8").save(image_path)
            response = Mock()
            response.raise_for_status.return_value = None
            response.json.return_value = {
                "candidates": [
                    {"content": {"parts": [{"text": json.dumps({"s": "Ambiente bem iluminado.", "c": 0.9})}]}}
                ]
            }

            with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
                "video_pipeline.reference_analyzer.requests.post", return_value=response
            ) as post:
                references = analyze_references(
                    raw_references=[{"path": str(image_path), "usage": "inspiration"}],
                    base_dir=Path(temp_dir),
                    enable_multimodal=True,
                )

        request = post.call_args.kwargs["json"]
        inline_image = request["contents"][0]["parts"][1]["inlineData"]
        self.assertEqual(inline_image["mimeType"], "image/jpeg")
        image_bytes = base64.b64decode(inline_image["data"])
        with Image.open(io.BytesIO(image_bytes)) as resized:
            self.assertLessEqual(max(resized.size), 512)
        self.assertEqual(request["generationConfig"]["maxOutputTokens"], 120)
        self.assertEqual(references[0].to_summary_dict()["multimodal_summary"], "Ambiente bem iluminado.")


if __name__ == "__main__":
    unittest.main()
