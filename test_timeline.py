import os
import sys
import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

with patch.dict(sys.modules, {"openai": Mock()}):
    from twitter_monitor import TwitterMonitor


@patch.dict(os.environ, {"BLIPBIRD_API_KEY": "new"}, clear=True)
@patch("twitter_api_io_client.requests.get")
class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.monitor = TwitterMonitor.__new__(TwitterMonitor)
        self.monitor.config = {"twitter_provider": "blipbird", "twitterapi_io_key": "legacy"}

    def test_recent_posts(self, get):
        now = datetime.now(timezone.utc).strftime("%a %b %d %H:%M:%S %z %Y")
        posts = [{"id": str(i), "text": "post", "createdAt": now} for i in range(12)]
        posts.insert(0, {"id": "old", "createdAt": "Wed Jan 01 00:00:00 +0000 2020"})
        get.return_value.status_code = 200
        get.return_value.json.return_value = {"status": "success", "data": {"tweets": posts}}
        rows = self.monitor.fetch_twitter_data("example")
        self.assertEqual([t.id for t in rows], [str(i) for i in range(10)])
        self.assertEqual(get.call_count, 1)
        self.assertEqual(get.call_args.args[0], "https://api.blipbird.com/twitter/user/last_tweets")
        self.assertEqual(get.call_args.kwargs["headers"]["X-API-Key"], "new")
        self.assertFalse(get.call_args.kwargs["allow_redirects"])

    def test_no_key_fallback(self, get):
        del os.environ["BLIPBIRD_API_KEY"]
        self.assertEqual(self.monitor.fetch_twitter_data("example"), [])
        get.assert_not_called()

    def test_legacy_route(self, get):
        del self.monitor.config["twitter_provider"]
        get.return_value.status_code = 410
        self.assertEqual(self.monitor.fetch_twitter_data("example"), [])
        self.assertEqual(get.call_args.kwargs["headers"]["X-API-Key"], "legacy")
        self.assertEqual(get.call_count, 1)

    def test_error_envelope(self, get):
        get.return_value.status_code = 200
        get.return_value.json.return_value = {"status": "error", "message": "not found"}
        self.assertEqual(self.monitor.fetch_twitter_data("example"), [])


if __name__ == "__main__":
    unittest.main()
