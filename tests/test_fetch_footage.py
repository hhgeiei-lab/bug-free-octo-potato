import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import fetch_footage
from fetch_footage import _commons, _commons_license, _download, _nasa, fetch_one


class CommonsFootageTests(unittest.TestCase):
    def test_license_allowlist_rejects_noncommercial_and_mismatched_metadata(self):
        self.assertEqual(
            _commons_license({
                "LicenseShortName": {"value": "CC BY 4.0"},
                "LicenseUrl": {"value": "https://creativecommons.org/licenses/by/4.0/"},
            }),
            ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
        )
        self.assertIsNone(_commons_license({
            "LicenseShortName": {"value": "CC BY-NC 4.0"},
            "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-nc/4.0/"},
        }))
        self.assertIsNone(_commons_license({
            "LicenseShortName": {"value": "CC BY 4.0"},
            "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/4.0/"},
        }))

    def test_commons_search_filters_to_supported_hd_video_and_license(self):
        def page(page_id, license_name, license_url):
            return {
                "pageid": page_id,
                "title": f"File:architecture-clip-{page_id}.webm",
                "imageinfo": [{
                    "url": f"https://upload.wikimedia.org/wikipedia/commons/clip-{page_id}.webm",
                    "mime": "video/webm",
                    "width": 1920,
                    "height": 1080,
                    "size": 20_000_000,
                    "extmetadata": {
                        "LicenseShortName": {"value": license_name},
                        "LicenseUrl": {"value": license_url},
                        "Artist": {"value": "Creator"},
                    },
                }],
            }

        response = Mock()
        response.raise_for_status.return_value = None
        excluded = page(4, "CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/")
        excluded["title"] = "File:Children at an architecture building.webm"
        response.json.return_value = {"query": {"pages": {
            "1": page(1, "CC BY-NC 4.0", "https://creativecommons.org/licenses/by-nc/4.0/"),
            "2": page(2, "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
            "3": page(3, "CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
            "4": excluded,
        }}}
        with patch("fetch_footage.requests.get", return_value=response):
            results = _commons("architecture", set())
        self.assertEqual([item["asset_id"] for item in results], ["2", "3"])

    def test_free_commons_fetch_needs_no_provider_key_and_records_attribution(self):
        asset = {
            "url": "https://upload.wikimedia.org/wikipedia/commons/clip.webm",
            "provider": "Wikimedia Commons",
            "asset_id": "42",
            "title": "A real building",
            "page_url": "https://commons.wikimedia.org/wiki/File:A_real_building.webm",
            "license": "CC BY 4.0",
            "license_url": "https://creativecommons.org/licenses/by/4.0/",
            "creator": "Creator",
            "width": 1920,
            "height": 1080,
            "size": 10_000_000,
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "footage" / "clips").mkdir(parents=True)
            manifest_path = root / "footage" / "manifest.json"
            manifest_path.write_text('{"clips": []}', encoding="utf-8")
            with (
                patch.object(fetch_footage, "ROOT", root),
                patch("fetch_footage.load_dotenv"),
                patch("fetch_footage._commons", return_value=[asset]) as commons,
                patch("fetch_footage._download") as download,
            ):
                result = fetch_one("architecture")
            saved = json.loads(manifest_path.read_text(encoding="utf-8"))["clips"][0]
        commons.assert_called_once_with("architecture", set())
        download.assert_called_once()
        self.assertTrue(result["production_allowed"])
        self.assertTrue(saved["rights_confirmed"])
        self.assertEqual(saved["content_mode"], "documentary")
        self.assertIn("Creator", saved["attribution"])
        self.assertEqual(saved["license"], "CC BY 4.0")

    def test_nasa_fetch_falls_back_without_keys_and_records_source_review(self):
        asset = {
            "url": "https://images-assets.nasa.gov/video/landsat/GSFC_20120305_Landsat_Vegas_Wide~orig.mp4",
            "provider": "NASA",
            "asset_id": "GSFC_20120305_Landsat_Vegas_Wide",
            "title": "Las Vegas from Landsat",
            "page_url": "https://images.nasa.gov/details/GSFC_20120305_Landsat_Vegas_Wide",
            "license": "NASA media guidelines (third-party exceptions apply)",
            "license_url": fetch_footage.NASA_MEDIA_GUIDELINES,
            "creator": "NASA GSFC; Landsat data jointly managed by NASA and USGS",
            "description": "Landsat data showing Las Vegas urban growth.",
            "width": 1280,
            "height": 720,
            "size": 34_000_000,
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "footage" / "clips").mkdir(parents=True)
            manifest_path = root / "footage" / "manifest.json"
            manifest_path.write_text('{"clips": []}', encoding="utf-8")
            with (
                patch.object(fetch_footage, "ROOT", root),
                patch("fetch_footage.load_dotenv"),
                patch.dict("fetch_footage.os.environ", {"PEXELS_API_KEY": "", "PIXABAY_API_KEY": ""}),
                patch("fetch_footage._commons", return_value=[]) as commons,
                patch("fetch_footage._nasa", return_value=[asset]) as nasa,
                patch("fetch_footage._download") as download,
            ):
                result = fetch_one("urban architecture")
            saved = json.loads(manifest_path.read_text(encoding="utf-8"))["clips"][0]

        commons.assert_called_once()
        nasa.assert_called_once_with(set())
        download.assert_called_once()
        self.assertEqual(result["provider"], "NASA")
        self.assertTrue(result["production_allowed"])
        self.assertEqual(saved["rights_basis"], "public-domain")
        self.assertIn("third-party exceptions apply", saved["review_note"])
        self.assertIn("NASA and USGS", saved["attribution"])

    def test_fiction_search_never_falls_back_to_unrelated_nasa_documentary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "footage").mkdir()
            with (
                patch.object(fetch_footage, "ROOT", root),
                patch("fetch_footage.load_dotenv"),
                patch.dict("fetch_footage.os.environ", {"PEXELS_API_KEY": "", "PIXABAY_API_KEY": ""}),
                patch("fetch_footage._commons", return_value=[]),
                patch("fetch_footage._nasa") as nasa,
            ):
                with self.assertRaisesRegex(RuntimeError, "No reusable video source"):
                    fetch_one("rainy city at night", content_mode="fiction-film")

        nasa.assert_not_called()

    def test_nasa_search_accepts_gsfc_landsat_video_without_copyright_notice(self):
        search = Mock()
        search.raise_for_status.return_value = None
        search.json.return_value = {"collection": {"items": [{
            "data": [{
                "nasa_id": "GSFC_20120305_Landsat_Vegas_Wide",
                "title": "Las Vegas Landsat Urban Growth",
                "description": "A city timelapse from Landsat observations.",
                "center": "GSFC",
            }],
        }]}}
        assets = Mock()
        assets.raise_for_status.return_value = None
        assets.json.return_value = {"collection": {"items": [{
            "href": "https://images-assets.nasa.gov/video/landsat/GSFC_20120305_Landsat_Vegas_Wide~orig.mp4",
        }]}}
        metadata = Mock()
        metadata.raise_for_status.return_value = None
        metadata.json.return_value = {
            "QuickTime:SourceImageWidth": 1280,
            "QuickTime:SourceImageHeight": 720,
        }
        head = Mock()
        head.raise_for_status.return_value = None
        head.headers = {"content-length": "34000000", "content-type": "video/mp4"}

        with (
            patch("fetch_footage.requests.get", side_effect=[search, assets, metadata]),
            patch("fetch_footage.requests.head", return_value=head),
        ):
            results = _nasa(set())

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["provider"], "NASA")
        self.assertEqual(results[0]["width"], 1280)
        self.assertEqual(results[0]["height"], 720)

    def test_media_rate_limit_is_not_retried_and_partial_file_is_removed(self):
        response = Mock()
        response.status_code = 429
        response.headers = {"Retry-After": "60"}
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "clip.webm"
            with patch("fetch_footage.requests.get", return_value=response):
                with self.assertRaisesRegex(RuntimeError, "no retry was attempted"):
                    _download("https://upload.wikimedia.org/clip.webm", destination)
            self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
