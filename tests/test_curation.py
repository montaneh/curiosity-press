"""Exercise independent profiles, deterministic editorial choices and rejection counts."""
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from curiosity.config import load_config, validate
from curiosity.curate import load_candidates, select

FIXTURES = ROOT / "examples"
DAY = "2026-12-16"


def item(key, **changes):
    row = dict(title="潮池记录", summary="测量水深", tags=[], date=DAY, source="station",
               score=80, approved=True, whyRead="对比不同时间的读数",
               url="https://station.example.org/" + key)
    return {**row, **changes}


class CurationTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config(FIXTURES / "coast.json")
        self.cfg["issues"] = [DAY]

    def test_reader_switch_has_no_shared_state(self):
        def build(name):
            cfg = load_config(FIXTURES / (name + ".json"))
            return select(cfg, load_candidates(FIXTURES, cfg))
        coast = build("coast")
        sky, _ = build("sky")
        self.assertEqual(build("coast"), coast)
        self.assertEqual([len(rows) for rows in coast[0].values()], [2, 4])
        self.assertEqual({r["interest"] for r in sky[DAY]}, {"sky", "light"})
        self.assertEqual({r["source"] for r in sky[DAY]}, {"rooftop", "lamp"})

    def test_disabled_sources_are_not_opened(self):
        self.cfg["sources"][0].update(file="missing.json", enabled=False)
        rows = load_candidates(FIXTURES, validate(self.cfg))
        self.assertEqual({r["source"] for r in rows}, {"studio"})

    def test_lookback_includes_today_and_excludes_future(self):
        rows = [item(str(d), date=f"2026-12-{d}") for d in (13, 14, 16, 17)]
        issues, report = select(self.cfg, rows)
        self.assertEqual([r["date"] for r in issues[DAY]], [DAY, "2026-12-14"])
        self.assertEqual(report[DAY], {"selected": 2, "outside_window": 2})

    def test_require_approval_and_distinct_reason(self):
        rows = [item("a", approved=False), item("b", whyRead=""),
                item("c", whyRead=" 测量水深 "), item("d", whyRead="潮池记录")]
        issues, report = select(self.cfg, rows)
        self.assertEqual(issues, {})
        self.assertEqual(report[DAY], {"awaiting_approval": 1, "needs_reason": 3})
        self.cfg["curation"].update(requireApproval=False, requireWhyRead=False)
        self.assertEqual(len(select(self.cfg, rows[:2])[0][DAY]), 2)

    def test_keywords_normalize_width_case_and_whitespace(self):
        self.cfg["curation"]["exclude"] = ["paid ad"]
        self.cfg["interests"][0]["keywords"] = ["Moss"]
        rows = [item("a", tags=["ｍＯＳＳ", "街道"]), item("b", tags=["ＭＯＳＳ", "PAID  ad"]),
                item("c", score=59), item("d")]
        issues, report = select(self.cfg, rows)
        self.assertEqual([r["interest"] for r in issues[DAY]], ["shore"])
        self.assertEqual(report[DAY], {"selected": 1, "excluded": 1, "low_score": 1, "unmatched": 1})

    def test_rank_and_url_tiebreaker(self):
        rows = [item("z", score=60), item("a", score=60), item("b", date="2026-12-15")]
        for order, expected in [("score", ["b", "a"]), ("latest", ["a", "z"])]:
            self.cfg["curation"]["order"] = order
            chosen = select(self.cfg, rows)
            self.assertEqual(chosen, select(self.cfg, list(reversed(rows))))
            self.assertEqual([r["url"].split("/")[-1] for r in chosen[0][DAY]], expected)

    def test_each_cap_is_independent(self):
        for key, reason in [("perSource", "source_full"), ("limit", "interest_full"),
                            ("maxItems", "issue_full")]:
            with self.subTest(limit=key):
                cfg = deepcopy(self.cfg)
                group = cfg["interests"][0] if key == "limit" else cfg["curation"]
                group[key] = 1
                issues, report = select(cfg, [item("a"), item("b", score=90)])
                self.assertEqual(issues[DAY][0]["score"], 90)
                self.assertEqual(report[DAY], {"selected": 1, reason: 1})

    def test_url_identity_retains_reference_and_distinct_content(self):
        first = item("story?q=1&lang=en&utm_medium=news#part", score=90)
        rows = [first, item("story?lang=en&q=1&gclid=123"), item("story?q=2&lang=en")]
        issues, report = select(self.cfg, rows)
        self.assertEqual([r["url"] for r in issues[DAY]], [first["url"], rows[2]["url"]])
        self.assertEqual(report[DAY], {"selected": 2, "duplicate": 1})

    def test_previous_selection_blocks_repeats_but_not_overflow(self):
        tomorrow = "2026-12-17"
        self.cfg["issues"].append(tomorrow)
        self.cfg["curation"]["maxItems"] = 1
        rows = [item("a"), item("b")]
        issues, report = select(self.cfg, rows)
        self.assertEqual([v[0]["url"] for v in issues.values()], [r["url"] for r in rows])
        self.assertEqual(report[tomorrow], {"duplicate": 1, "selected": 1})

    def test_publish_path_normalization_and_rejection(self):
        self.cfg["publish"]["baseUrl"] = "https://press.example.org/a/b"
        self.assertEqual(validate(self.cfg)["publish"]["baseUrl"], "https://press.example.org/a/b/")
        for tail in ("a/../b", "%2e%2e/b", "/b", "a?q=1", "a#b"):
            self.cfg["publish"]["baseUrl"] = "https://press.example.org/" + tail
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                validate(self.cfg)

    def test_unsafe_settings_and_ambiguous_ids(self):
        for path, value in [
            (("theme", "accent"), "#123456}body{"), (("sources", 0, "file"), "../private.json"),
            (("sources", 1, "id"), "station"), (("interests", 1, "id"), "shore"),
            (("interests", 0, "id"), "../x"), (("issues",), [DAY, DAY]),
            (("curation", "order"), "random"), (("curation", "perSource"), True),
            (("curation", "requireApproval"), "false"), (("unknown",), 1),
        ]:
            cfg = deepcopy(self.cfg)
            parent = cfg
            for part in path[:-1]:
                parent = parent[part]
            parent[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                validate(cfg)

    def test_duplicate_json_keys_are_rejected(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            path.write_text('{"version":1,"version":2}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                load_config(path)


if __name__ == "__main__":
    unittest.main()
