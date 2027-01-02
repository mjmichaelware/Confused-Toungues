"""Atom Q-09: the model is a guest. With none chosen, every question of the bench still gets its whole answer, and nobody says sorry."""

import json
import re
import unittest

from src.claim import plain
from tests import agent_test, claims_bench

SORRY = re.compile(r"\b(sorry|apolog\w+|unfortunately|unavailable|unable|as an AI|can(no|')t help|try again later|error)\b", re.I)


class NoModel(agent_test.Agent):
    def test_Q09_the_bench_passes_with_no_model(self):
        marker = claims_bench.Marker(self.db)
        rows, right, packets = claims_bench.questions(), 0, 0
        for number, text in rows:
            got = agent_test.flow.answer(self.kernel(asked=True), text)
            told = json.dumps({k: v for k, v in got.items() if k not in ("packet", "read")}, ensure_ascii=False)
            self.assertIsNone(SORRY.search(told), (text, told[:300]))
            right += number in [c["number"] for c in got["read"]["claims"]]
            if got["kind"] != "answer":
                self.assertTrue(got.get("line") or got["kind"] == "lesson", text)  # it asks which one, or says where to go
                continue
            packets += 1
            self.assertEqual(got["written"]["sentences"], [], text)
            self.assertEqual(marker.faults(got["packet"]), ([], []), text)
            self.assertTrue(got["packet"]["verses"] and plain.text(got["packet"]), text)
        self.assertGreaterEqual(right / len(rows), .9, f"{right} of {len(rows)}")
        self.assertGreaterEqual(packets / len(rows), .9, f"{packets} of {len(rows)}")


if __name__ == "__main__":
    unittest.main()
