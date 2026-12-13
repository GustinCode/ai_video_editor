import tempfile
import unittest
from pathlib import Path

from PIL import Image

from video_pipeline.scene_ir.assets import AssetManifest, AssetResolutionError
from video_pipeline.scene_ir.timing import (
    FrameInterval,
    build_contiguous_scene_intervals,
    duration_seconds_to_total_frames,
    find_overlapping_intervals,
    frames_to_seconds,
    normalized_rect_to_px,
    normalized_to_px,
    seconds_to_frames,
)


class TimingAndAssetsTests(unittest.TestCase):
    def test_fps_conversions_and_rounding_policy(self) -> None:
        self.assertEqual(seconds_to_frames(0.0, 30), 0)
        self.assertEqual(seconds_to_frames(1.5, 30), 45)
        self.assertEqual(seconds_to_frames(4.4, 30), 132)
        self.assertEqual(seconds_to_frames(1.0, 60), 60)
        self.assertAlmostEqual(frames_to_seconds(132, 30), 4.4)
        self.assertEqual(duration_seconds_to_total_frames(18.6, 30), 558)

    def test_half_open_intervals_and_overlap_detection(self) -> None:
        a = FrameInterval(0, 90)
        b = FrameInterval(90, 180)
        c = FrameInterval(89, 120)

        self.assertTrue(a.contains(0))
        self.assertFalse(a.contains(90))
        self.assertFalse(a.overlaps(b))
        self.assertTrue(a.overlaps(c))
        self.assertEqual(find_overlapping_intervals([a, b]), [])
        self.assertEqual(find_overlapping_intervals([a, b, c]), [(0, 2), (1, 2)])

        with self.assertRaises(ValueError):
            FrameInterval(50, 50)

    def test_contiguous_timeline_matches_audio_duration_within_frame_tolerance(self) -> None:
        beats = [
            {"id": "b1", "startSec": 0.0, "endSec": 4.41},
            {"id": "b2", "startSec": 4.41, "endSec": 9.83},
            {"id": "b3", "startSec": 9.83, "endSec": 14.17},
        ]
        total_frames, intervals = build_contiguous_scene_intervals(beats, total_duration_sec=14.17, fps=30)
        self.assertEqual(intervals[0].start_frame, 0)
        self.assertEqual(intervals[-1].end_frame, total_frames)
        for i in range(len(intervals) - 1):
            self.assertEqual(intervals[i].end_frame, intervals[i + 1].start_frame)

        ir_seconds = frames_to_seconds(total_frames, 30)
        self.assertLessEqual(abs(ir_seconds - 14.17), 1.0 / 30.0 + 1e-6)

    def test_normalized_to_pixel_coordinates(self) -> None:
        self.assertEqual(normalized_to_px(0.5, 0.25, 1080, 1920), (540.0, 480.0))
        rect = normalized_rect_to_px(0.1, 0.2, 0.8, 0.5, 1080, 1920)
        self.assertEqual(rect, {"x": 108.0, "y": 384.0, "width": 864.0, "height": 960.0})
        with self.assertRaises(ValueError):
            normalized_to_px(1.2, 0.5, 1080, 1920)

    def test_asset_manifest_rejects_missing_files_inspiration_and_mime_mismatch(self) -> None:
        manifest = AssetManifest()
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            with self.assertRaises(AssetResolutionError):
                manifest.register_local_file("missing", tmp / "nope.png", media_type="image")

            img_path = tmp / "sample.png"
            Image.new("RGB", (64, 64), (20, 40, 80)).save(img_path)

            # Não permite registrar referência somente de inspiração
            with self.assertRaises(AssetResolutionError):
                manifest.register_local_file(
                    "insp_01", img_path, media_type="image", usage="inspiration"
                )

            # Não permite registrar PNG como áudio (incompatibilidade de MIME)
            with self.assertRaises(AssetResolutionError):
                manifest.register_local_file("wrong_mime", img_path, media_type="audio")

            rec = manifest.register_local_file("valid_img", img_path, media_type="image")
            self.assertEqual(rec.mime_type, "image/png")
            manifest.verify_all()


if __name__ == "__main__":
    unittest.main()
