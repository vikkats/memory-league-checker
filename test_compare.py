import json
import unittest
from pathlib import Path
from compare import compare

class Checker(unittest.TestCase):
    def setUp(self):
        self.rows = [json.loads(x) for x in Path(__file__).with_name("examples.jsonl").read_text().splitlines()]

    def test_examples(self):
        results = list(map(compare, self.rows))
        self.assertEqual([r["finding"] for r in results], ["Retrieval conflict", "Stale context", "Output drift", "Changed inputs", "Stable"])
        self.assertEqual([r["ci_fail"] for r in results], [True]*4+[False])
        self.assertEqual(results[0]["after"]["target_rank"], 2)
        self.assertEqual(results[0]["after"]["leaked_ids"], ["pro-v2"])

    def test_changed_settings_mask_drift(self):
        x = self.rows[2]
        x["after"]["settings_hash"] = "different"
        self.assertNotIn("Output drift", compare(x)["signals"])

    def test_correct_label_does_not_hide_leak(self):
        x = self.rows[1]
        x["after"]["answer"] = x["expected"]
        self.assertTrue(compare(x)["ci_fail"])

    def test_missing(self):
        x = self.rows[4]
        x["after"].update(context=[], ranked=[])
        self.assertEqual(len(compare(x)["after"]["flags"]), 2)

    def test_invalid(self):
        x = self.rows[0]
        x["after"]["ranked"].reverse()
        with self.assertRaises(ValueError):
            compare(x)
        x["after"]["ranked"] = []
        x["forbidden"].append(x["target"])
        with self.assertRaises(ValueError):
            compare(x)

    def test_same_model(self):
        x = self.rows[2]
        x["after"]["model"] = x["before"]["model"]
        self.assertFalse(compare(x)["model_changed"])
        self.assertEqual(compare(x)["finding"], "Output drift")
