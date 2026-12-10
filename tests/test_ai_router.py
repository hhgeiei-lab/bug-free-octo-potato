import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_router import (
    Provider,
    ProviderError,
    QuotaExhausted,
    _request,
    generate_original_film_script,
    generate_text,
)


class AIRouterTests(unittest.TestCase):
    def test_quota_response_stops_instead_of_hopping(self):
        provider = Provider("test", "openai", "https://example.invalid/v1", "secret", "model")
        response = Mock(status_code=429, ok=False)
        with patch("ai_router.requests.post", return_value=response):
            with self.assertRaises(QuotaExhausted):
                _request(provider, "prompt", 10)

    def test_temporary_outage_falls_back_to_configured_provider(self):
        first = Provider("first", "openai", "https://one.invalid/v1", "key1", "model1")
        second = Provider("second", "openai", "https://two.invalid/v1", "key2", "model2")
        with patch("ai_router.configured_providers", return_value=[first, second]):
            with patch("ai_router._request", side_effect=[ProviderError("temporary"), "answer"]) as request:
                result = generate_text("prompt")
        self.assertEqual(result["provider"], "second")
        self.assertEqual(result["text"], "answer")
        self.assertEqual(request.call_count, 2)

    def test_film_script_prompt_requires_originality_and_no_style_imitation(self):
        provider = Provider("test", "openai", "https://example.invalid/v1", "key", "model")
        with patch("ai_router.configured_providers", return_value=[provider]):
            with patch("ai_router._request", return_value="نص أصلي") as request:
                result = generate_original_film_script("A night-shift engineer follows a signal.")

        self.assertEqual(result["text"], "نص أصلي")
        prompt = request.call_args.args[1]
        self.assertIn("do not imitate", prompt)
        self.assertIn("first five seconds", prompt)
        self.assertIn("Do not claim", prompt)


if __name__ == "__main__":
    unittest.main()
