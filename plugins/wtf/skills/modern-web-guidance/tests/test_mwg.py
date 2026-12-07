"""Tests for the offline Modern Web Guidance search (stdlib unittest)."""

import io
import unittest.mock
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import mwg  # noqa: E402

IDX = mwg.Index()


def ids(query):
    return [h["id"] for h in IDX.search(query)]


class SearchTest(unittest.TestCase):
    def test_every_guide_is_indexed_with_unique_id(self):
        files = [p for p in mwg.GUIDES_DIR.rglob("*.md") if p.name != "README.md"]
        self.assertEqual(len(IDX.guides), len(files))
        self.assertGreater(len(files), 150)

    def test_common_agent_queries_find_the_right_guide(self):
        cases = {
            "light dismiss dialog": "light-dismiss-a-dialog",
            "responsive data table": "responsive-table",
            "confirmation modal dialog": "dialog",
            "tooltip anchor positioning": "position-aware-tooltips",
            "dark mode toggle": "dark-mode-toggle",
            "auto sizing textarea": "form-fields-automatically-fit-contents",
            "passkey sign in": "passkeys",
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                self.assertIn(expected, ids(query)[:5], ids(query))

    def test_synonym_maps_modal_to_dialog(self):
        self.assertIn("dialog", ids("modal"))

    def test_out_of_scope_queries_return_nothing(self):
        for query in ["kubernetes helm chart", "python pandas groupby", "terraform aws module"]:
            with self.subTest(query=query):
                self.assertEqual(ids(query), [])

    def test_results_are_capped_and_described(self):
        hits = IDX.search("animate dialog backdrop")
        self.assertLessEqual(len(hits), mwg.DEFAULT_LIMIT)
        for h in hits:
            self.assertTrue(h["description"])
            self.assertNotIn("npx", h["description"])

    def test_discipline_guides_are_labelled(self):
        g = IDX.guides["html"]
        self.assertTrue(mwg.describe(g).startswith("Broad discipline guide"))


class RetrieveTest(unittest.TestCase):
    def test_retrieve_rewrites_npx_cross_references(self):
        with_refs = [g for g in IDX.guides if "npx -y modern-web-guidance" in IDX.guides[g]["body"]]
        self.assertTrue(with_refs)
        for gid in with_refs:
            out = IDX.retrieve(gid)
            self.assertNotIn("npx -y modern-web-guidance", out, gid)

    def test_cross_references_point_at_existing_guides(self):
        missing = set()
        for g in IDX.guides.values():
            for ref in mwg.NPX_REF.findall(g["body"]):
                if ref not in IDX.guides:
                    missing.add(ref)
        self.assertEqual(missing, set())

    def test_cli_unknown_id_exits_1(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(mwg.main(["retrieve", "no-such-guide"]), 1)

    def test_cli_search_prints_json(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = mwg.main(["search", "native progress bar"])
        self.assertEqual(code, 0)
        self.assertIn("progress", [h["id"] for h in json.loads(buf.getvalue())])

    def test_cli_retrieve_limits_combined_inline_output(self):
        small = sorted((len(IDX.retrieve(g).encode()), g) for g in IDX.guides)
        # Pick two guides that each fit inline but together exceed the limit.
        fits = [g for n, g in small if n < mwg.INLINE_LIMIT and n > mwg.INLINE_LIMIT / 2]
        self.assertGreaterEqual(len(fits), 2)
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(mwg.main(["retrieve", f"{fits[0]},{fits[1]}"]), 0)
        out = buf.getvalue()
        self.assertLessEqual(len(out.encode()), mwg.INLINE_LIMIT + 1000)
        self.assertIn("Read this file in full", out)

    def test_cli_usage_error_exits_2(self):
        with redirect_stdout(io.StringIO()), unittest.mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(mwg.main(["bogus"]), 2)


if __name__ == "__main__":
    unittest.main()
