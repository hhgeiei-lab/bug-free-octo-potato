import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from video_generator import load_cleared_footage


class FootageRightsTests(unittest.TestCase):
    def test_empty_manifest_does_not_invent_or_substitute_footage(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "footage").mkdir()
            (root / "footage" / "manifest.json").write_text('{"clips": []}', encoding="utf-8")
            self.assertEqual(load_cleared_footage(root), [])

    def test_unconfirmed_rights_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "footage").mkdir()
            (root / "footage" / "manifest.json").write_text(json.dumps({
                "clips": [{
                    "path": "footage/clips/clip.mp4",
                    "rights_basis": "original",
                    "rights_confirmed": False,
                    "attribution": "Recorded by channel owner",
                }],
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Rights confirmation"):
                load_cleared_footage(root)

    def test_fiction_mode_uses_only_the_matching_story_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "footage" / "clips").mkdir(parents=True)
            for name in ("film.mp4", "documentary.mp4"):
                (root / "footage" / "clips" / name).write_bytes(b"")
            (root / "footage" / "manifest.json").write_text(json.dumps({
                "clips": [
                    {
                        "path": "footage/clips/film.mp4",
                        "rights_basis": "licensed",
                        "rights_confirmed": True,
                        "attribution": "Licensed source",
                        "content_mode": "fiction-film",
                        "content_id": "story-a",
                    },
                    {
                        "path": "footage/clips/documentary.mp4",
                        "rights_basis": "public-domain",
                        "rights_confirmed": True,
                        "attribution": "NASA source",
                        "content_mode": "documentary",
                        "content_id": None,
                    },
                ],
            }), encoding="utf-8")

            selected = load_cleared_footage(root, "fiction-film", "story-a")

        self.assertEqual([path.name for path in selected], ["film.mp4"])


if __name__ == "__main__":
    unittest.main()
