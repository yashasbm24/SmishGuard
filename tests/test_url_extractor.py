
import unittest

from sandbox.url_extractor import extract_urls


class TestURLExtractor(unittest.TestCase):

    def test_https_url(self):
        text = "Visit https://example.com/login"
        urls = extract_urls(text)

        self.assertEqual(
            urls,
            ["https://example.com/login"]
        )

    def test_www_url(self):
        text = "Visit www.example.com/track"
        urls = extract_urls(text)

        self.assertEqual(
            urls,
            ["http://www.example.com/track"]
        )

    def test_multiple_urls(self):
        text = (
            "Visit https://example.com or "
            "https://example.org"
        )

        urls = extract_urls(text)

        self.assertEqual(len(urls), 2)

    def test_duplicate_urls(self):
        text = (
            "Visit https://example.com and "
            "https://example.com"
        )

        urls = extract_urls(text)

        self.assertEqual(len(urls), 1)

    def test_trailing_punctuation(self):
        text = "Visit https://example.com/verify."

        urls = extract_urls(text)

        self.assertEqual(
            urls,
            ["https://example.com/verify"]
        )

    def test_no_url(self):
        text = "Your package has arrived."

        urls = extract_urls(text)

        self.assertEqual(urls, [])


if __name__ == "__main__":
    unittest.main()
