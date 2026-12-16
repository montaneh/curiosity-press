"""Reserved addresses only. The renderer never downloads external media."""
import unittest

from curiosity.features import features, validate_features

IMAGE = {"url": "https://img.example.org/map.jpg", "page": "https://img.example.org/map",
         "credit": "制图组", "alt": "地图", "license": "示意"}
NOTE = {"title": "研究笔记", "text": "第一段\n第二段"}


class FeatureTests(unittest.TestCase):
    def test_plain_or_expanded(self):
        self.assertEqual(features({}, False), "")
        self.assertIn('class="annotation"><summary>', features({"note": NOTE}, False))
        self.assertIn('class="annotation" open>', features({"note": NOTE}, True))

    def test_credit_and_escaping(self):
        html = features({"note": dict(NOTE, text="<script>"),
                         "image": dict(IMAGE, alt='"><script>')}, False)
        self.assertNotIn("<script>", html)
        self.assertEqual(html.count("&lt;script&gt;"), 2)
        for text in ("制图组", "示意", IMAGE["page"], IMAGE["url"], 'referrerpolicy="no-referrer"'):
            self.assertIn(text, html)

    def test_invalid_features(self):
        for row in ({"image": None}, {"note": []}, {"note": dict(NOTE, text=" ")},
                    {"note": dict(NOTE, title="a"*121)}, {"note": dict(NOTE, html=True)},
                    {"image": dict(IMAGE, url="javascript:1")},
                    {"image": dict(IMAGE, page="http://example.org")},
                    {"image": dict(IMAGE, credit="")}, {"image": dict(IMAGE, license="")},
                    {"image": dict(IMAGE, url=IMAGE["url"] + "?token=private")}):
            with self.subTest(row=row), self.assertRaises(ValueError):
                validate_features(row)
