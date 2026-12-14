import json
import tempfile
import unittest
from pathlib import Path

from config.social_presets import get_preset
from main import load_video_brief, main, parse_args
from skills.impeccable_director import _build_adaptive_beats, _detect_domain


class VideoBriefTemplateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.topic = "Como organizar as financas"
        self.domain = _detect_domain(self.topic)
        self.preset = get_preset("9:16")

    def test_listicle_uses_brief_points_and_cta(self) -> None:
        brief = {
            "key_points": ["Ponto um", "Ponto dois", "Ponto tres", "Ignorado"],
            "cta": "Salve para rever.",
        }

        beats = _build_adaptive_beats(
            self.topic, self.domain, self.preset, brief=brief, template="listicle"
        )

        self.assertEqual([beat["id"] for beat in beats], ["hook", "point_1", "point_2", "point_3", "payoff"])
        self.assertEqual([beat["narration"] for beat in beats[1:4]], brief["key_points"][:3])
        self.assertEqual(beats[-1]["narration"], brief["cta"])

    def test_format_only_brief_preserves_curated_topic_script(self) -> None:
        topic = "Como funciona DNS"
        beats = _build_adaptive_beats(
            topic,
            _detect_domain(topic),
            self.preset,
            brief={"ratio": "9:16"},
            template="educational",
        )

        self.assertEqual(beats[0]["headline"], "O SEGREDO POR TRÁS DE CADA CLIQUE")

    def test_myth_busting_uses_provided_claim_and_correction(self) -> None:
        brief = {"myth": "Uma ideia comum", "correction": "A explicacao correta"}

        beats = _build_adaptive_beats(
            self.topic, self.domain, self.preset, brief=brief, template="myth_busting"
        )

        self.assertEqual(beats[1]["narration"], brief["myth"])
        self.assertEqual(beats[2]["narration"], brief["correction"])

    def test_promo_only_adds_proof_when_supplied(self) -> None:
        brief = {"product": "Meu Produto", "benefits": ["Beneficio concreto"]}

        beats = _build_adaptive_beats(
            self.topic, self.domain, self.preset, brief=brief, template="product_promo"
        )

        self.assertNotIn("proof", [beat["id"] for beat in beats])
        self.assertEqual(beats[1]["narration"], "Beneficio concreto")

    def test_example_brief_is_valid(self) -> None:
        example = Path(__file__).resolve().parents[1] / "examples" / "brief_reels.json"

        brief = load_video_brief(example)

        self.assertEqual(brief["topic"], "Organização financeira para autônomos")
        self.assertEqual(brief["ratio"], "9:16")

    def test_unknown_brief_fields_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "brief.json"
            path.write_text(json.dumps({"topic": "Teste", "audiencee": "Publico"}), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Campos desconhecidos"):
                load_video_brief(path)

    def test_parse_args_accepts_output_and_result_json(self) -> None:
        args = parse_args(["--topic", "Teste DNS", "--ratio", "9:16", "--output", "/tmp/out.mp4", "--result-json", "/tmp/res.json"])
        self.assertEqual(args.output, Path("/tmp/out.mp4"))
        self.assertEqual(args.result_json, Path("/tmp/res.json"))

    def test_plan_only_writes_structured_result_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            brief_path = Path(temp_dir) / "brief.json"
            result_path = Path(temp_dir) / "result.json"
            brief_path.write_text(
                json.dumps(
                    {
                        "topic": "Por que seu computador esta lento?",
                        "ratio": "9:16",
                        "duration_sec": 30,
                        "template": "diagnostic_reasons",
                        "platform": "instagram_reels",
                        "audience": "Pessoas que usam computador para trabalho ou estudo",
                        "objective": "Explicar causas comuns de lentidao",
                        "tone": "claro, direto e pratico",
                        "key_points": [
                            "Muitos programas iniciam com o sistema",
                            "Armazenamento quase cheio reduz desempenho",
                            "Poeira e calor afetam a estabilidade",
                        ],
                        "proof_points": [],
                        "cta": "Salve este video e confira o seu computador.",
                    }
                ),
                encoding="utf-8",
            )
            rc = main(["--brief", str(brief_path), "--plan-only", "--result-json", str(result_path)])
            self.assertEqual(rc, 0)
            self.assertTrue(result_path.is_file())
            payload = json.loads(result_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["mode"], "plan_only")
            self.assertTrue(payload["passed"])
            self.assertEqual(payload["aspect_ratio"], "9:16")
            self.assertEqual(payload["width"], 1080)
            self.assertEqual(payload["height"], 1920)
            self.assertGreaterEqual(payload["scene_count"], 5)


if __name__ == "__main__":
    unittest.main()
