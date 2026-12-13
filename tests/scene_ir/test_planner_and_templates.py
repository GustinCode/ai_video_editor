import tempfile
import unittest
from pathlib import Path

from config.social_presets import get_preset
from skills.impeccable_director import SCRIPT_TEMPLATES, generate_storyboard
from video_pipeline.scene_ir.capabilities import REMOTION_CAPABILITIES
from video_pipeline.storyboard_planner import verify_no_fabricated_claims
from video_pipeline.template_registry import list_scene_templates


class PlannerAndTemplatesTests(unittest.TestCase):
    def test_every_registered_scene_template_resolves_to_remotion_capability(self) -> None:
        templates = list_scene_templates()
        self.assertGreaterEqual(len(templates), 8)
        for spec in templates:
            self.assertIn(spec.template_id, REMOTION_CAPABILITIES.supported_templates)
            for elem_type in spec.supported_elements:
                self.assertIn(elem_type, REMOTION_CAPABILITIES.supported_element_types)
            for tr in spec.allowed_transitions:
                self.assertIn(tr, REMOTION_CAPABILITIES.supported_transitions)

    def test_all_script_templates_produce_valid_storyboard_plans(self) -> None:
        preset = get_preset("9:16")
        sample_briefs = {
            "educational": {"topic": "Como funciona cache HTTP"},
            "listicle": {"topic": "Segurança em APIs", "key_points": ["Auth forte", "Rate limit", "Logs limpos"]},
            "myth_busting": {"topic": " Redes Wi-Fi", "myth": "Mais barras significam internet rápida", "correction": "Latência e canal definem a qualidade real"},
            "product_promo": {"topic": "Monitoramento Web", "product": "PulseGuard", "benefits": ["Alertas em tempo real", "Painel unificado"]},
            "before_after": {"topic": "Organização de código", "before_points": ["Deploy manual lento"], "after_points": ["Pipeline automatizado"]},
            "commercial_showcase": {"topic": "Manutenção preventiva de computadores", "product": "TechCare"},
            "diagnostic_reasons": {"topic": "Computador lento no trabalho"},
        }
        with tempfile.TemporaryDirectory() as tmp_dir:
            for idx, tpl in enumerate(SCRIPT_TEMPLATES):
                out_path = Path(tmp_dir) / f"sb_{idx}_{tpl}.json"
                brief = sample_briefs[tpl]
                sb = generate_storyboard(
                    topic=brief["topic"],
                    preset=preset,
                    fps=30,
                    output_json_path=out_path,
                    brief=brief,
                    template=tpl,
                )
                self.assertIn("storyboard_plan", sb)
                plan = sb["storyboard_plan"]
                self.assertEqual(plan["scenes"][0]["purpose"], "hook")
                self.assertEqual(plan["scenes"][-1]["purpose"], "payoff")
                self.assertTrue(sb["storyboard_checks"]["valid"])

    def test_missing_factual_evidence_is_reported_not_fabricated(self) -> None:
        preset = get_preset("4:5")
        brief = {
            "topic": "Gestão de tarefas",
            "product": "FocusFlow",
            "benefits": ["Organize entregas da equipe em um quadro único"],
        }
        with tempfile.TemporaryDirectory() as tmp_dir:
            sb = generate_storyboard(
                topic=brief["topic"],
                preset=preset,
                fps=30,
                output_json_path=Path(tmp_dir) / "promo.json",
                brief=brief,
                template="product_promo",
            )
            plan = sb["storyboard_plan"]
            self.assertTrue(len(plan.get("omitted_missing_evidence", [])) >= 1)
            purposes = [s["purpose"] for s in plan["scenes"]]
            self.assertNotIn("proof", purposes)

    def test_fabricated_numeric_claims_guard_blocks_unbacked_statistics(self) -> None:
        allowed_sources = ["Organize suas finanças separando despesas fixas e variáveis."]
        safe_rewrite = [
            {"headline": "SEPARE SUAS CONTAS", "narration": "Divida gastos fixos e variáveis toda semana."}
        ]
        ok, violations = verify_no_fabricated_claims(safe_rewrite, allowed_sources)
        self.assertTrue(ok)
        self.assertEqual(violations, [])

        hallucinated_rewrite = [
            {"headline": "ECONOMIZE 87% AGORA", "narration": "Clientes economizam R$ 4500 em 14 dias."}
        ]
        ok2, violations2 = verify_no_fabricated_claims(hallucinated_rewrite, allowed_sources)
        self.assertFalse(ok2)
        self.assertGreaterEqual(len(violations2), 2)


if __name__ == "__main__":
    unittest.main()
