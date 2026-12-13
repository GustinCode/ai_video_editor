import json
import tempfile
import unittest
import wave
from pathlib import Path

from video_pipeline.converter import convert_storyboard_to_scene_ir
from video_pipeline.renderers.remotion_adapter import RemotionAdapter
from video_pipeline.scene_ir.assets import AssetManifest, AssetResolutionError
from video_pipeline.scene_ir.capabilities import UnsupportedCapabilityError

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


class ConverterAndRemotionAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.legacy_sb = json.loads((FIXTURES_DIR / "legacy_storyboard.json").read_text(encoding="utf-8"))
        self.legacy_timings = json.loads((FIXTURES_DIR / "legacy_timings.json").read_text(encoding="utf-8"))
        self.legacy_captions = json.loads((FIXTURES_DIR / "legacy_captions.json").read_text(encoding="utf-8"))
        self.legacy_props = json.loads((FIXTURES_DIR / "legacy_remotion_props.json").read_text(encoding="utf-8"))

    def test_legacy_and_scene_ir_remotion_props_parity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            wav_path = tmp / "voiceover.wav"
            with wave.open(str(wav_path), "wb") as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(48000)
                wf.writeframes(b"\x00\x00\x00\x00" * 4800)

            manim_path = tmp / "diagram.mp4"
            manim_path.write_bytes(b"\x00\x00\x00\x18ftypmp42")

            manifest = AssetManifest()
            manifest.register_local_file("audio_master", wav_path, media_type="audio")
            manifest.register_local_file("manim_diagram_01", manim_path, media_type="manim_video")

            scene_ir = convert_storyboard_to_scene_ir(
                storyboard=self.legacy_sb,
                timings_data=self.legacy_timings,
                captions=self.legacy_captions,
                asset_manifest=manifest,
                ir_id="ir_testrun1",
            )
            adapter = RemotionAdapter()
            compiled = adapter.compile(scene_ir, verify_files_exist=True)
            ir_props = adapter.build_render_payload(compiled, run_id="testrun1")

            self.assertEqual(ir_props["topic"], self.legacy_props["topic"])
            self.assertEqual(ir_props["preset"]["aspect_ratio"], self.legacy_props["preset"]["aspect_ratio"])
            self.assertEqual(ir_props["preset"]["width"], self.legacy_props["preset"]["width"])
            self.assertEqual(ir_props["preset"]["height"], self.legacy_props["preset"]["height"])
            self.assertEqual(ir_props["totalDurationSec"], self.legacy_props["totalDurationSec"])
            self.assertEqual(ir_props["audioFileName"], self.legacy_props["audioFileName"])
            self.assertEqual(ir_props["manimFileName"], self.legacy_props["manimFileName"])
            self.assertEqual(ir_props["captions"], self.legacy_props["captions"])

            self.assertEqual(
                [b["id"] for b in ir_props["beats"]],
                [b["id"] for b in self.legacy_props["beats"]],
            )
            for ir_beat, leg_beat in zip(ir_props["beats"], self.legacy_props["beats"]):
                self.assertEqual(ir_beat["visual_type"], leg_beat["visual_type"])
                self.assertEqual(ir_beat["transition"], leg_beat["transition"])
                self.assertAlmostEqual(ir_beat["startSec"], leg_beat["startSec"], places=2)
                self.assertAlmostEqual(ir_beat["endSec"], leg_beat["endSec"], places=2)
                self.assertLess(ir_beat["startFrame"], ir_beat["endFrame"])

    def test_unsupported_3d_capability_fails_before_render(self) -> None:
        scene_ir = convert_storyboard_to_scene_ir(
            storyboard=self.legacy_sb,
            timings_data=self.legacy_timings,
            captions=self.legacy_captions,
            audio_asset_id=None,
            manim_asset_id=None,
        )
        scene_ir.scenes[0].elements[0].props["requires_3d"] = True
        adapter = RemotionAdapter()
        with self.assertRaises(UnsupportedCapabilityError) as ctx:
            adapter.compile(scene_ir, verify_files_exist=False)
        self.assertIn("3D", str(ctx.exception))

    def test_unresolved_placeholder_asset_rejected_before_render(self) -> None:
        sb = json.loads(json.dumps(self.legacy_sb))
        timings = json.loads(json.dumps(self.legacy_timings))
        timings["beats"][1]["included_asset_refs"] = ["unresolved_01"]

        with self.assertRaises(AssetResolutionError) as ctx:
            convert_storyboard_to_scene_ir(
                storyboard=sb,
                timings_data=timings,
                captions=[],
                audio_asset_id=None,
                manim_asset_id=None,
            )
        self.assertIn("unresolved_01", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
