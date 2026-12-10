import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from film_engine import STORIES, build_story, story_package


class FilmEngineTests(unittest.TestCase):
    def test_story_rotation_is_deterministic_and_varies_by_day(self):
        first_day = date(2026, 12, 6)
        first = build_story(first_day)
        self.assertEqual(build_story(first_day)["id"], first["id"])
        self.assertNotEqual(build_story(first_day + timedelta(days=1))["id"], first["id"])
        self.assertEqual(len(STORIES), 3)

    def test_each_story_has_a_hook_script_and_original_shot_prompts(self):
        for story in STORIES:
            with self.subTest(story=story["id"]):
                self.assertTrue(story["hook"])
                self.assertTrue(story["script"].startswith(story["hook"]))
                self.assertGreaterEqual(len(story["scenes"]), 5)
                self.assertTrue(all(scene["visual_prompt"] for scene in story["scenes"]))

    def test_package_discloses_prompts_are_not_generated_footage(self):
        package = story_package(build_story(date(2026, 12, 6)))
        self.assertIn("optimized local video rendering pipeline", package["visual_generation_note"])
        self.assertIn("Created as a new fictional story for this channel.", package["originality_note"])


if __name__ == "__main__":
    unittest.main()

