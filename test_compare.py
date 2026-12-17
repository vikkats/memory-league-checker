import json
import unittest
from pathlib import Path
from compare import compare

class Checker(unittest.TestCase):
    def setUp(self):
        self.rows = [json.loads(x) for x in Path(__file__).with_name("examples.jsonl").read_text().splitlines()]

    def test_examples(self):
        results = list(map(compare, self.rows))
        self.assertEqual([r["finding"] for r in results], ["Retrieval conflict", "Stale context", "Incorrect answer", "Incorrect answer", "Stable"])
        self.assertIn("Output drift", results[2]["signals"])
        self.assertIn("Changed inputs", results[3]["signals"])
        self.assertTrue(results[4]["model_changed"])
        self.assertFalse(results[4]["regressed"])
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
        self.assertEqual(compare(x)["finding"], "Incorrect answer")
        self.assertIn("Output drift", compare(x)["signals"])

    def test_score_noise_does_not_hide_a_wrong_answer(self):
        x = self.rows[4]
        x["before"]["answer"] = "PNG"
        x["after"]["answer"] = "PNG"
        x["after"]["ranked"] = [["format-v2", 0.960], ["format-v1", 0.79]]
        result = compare(x)
        self.assertEqual(result["finding"], "Incorrect answer")
        self.assertTrue(result["ci_fail"])
        self.assertEqual(result["regressed"], [])

    def test_tied_forbidden_record_conflicts(self):
        x = self.rows[4]
        x["after"]["ranked"] = [["format-v2", 0.9], ["format-v1", 0.9]]
        self.assertEqual(compare(x)["after"]["conflicts"], ["format-v1"])
        self.assertTrue(compare(x)["ci_fail"])

    def test_recovered_fix_is_not_called_drift(self):
        x = self.rows[2]
        x["before"]["answer"] = "9"
        x["after"]["answer"] = x["expected"]
        x["after"]["model"] = x["before"]["model"]
        result = compare(x)
        self.assertEqual(result["finding"], "Recovered")
        self.assertFalse(result["ci_fail"])
        self.assertEqual(result["regressed"], [])

    def test_new_stale_id_even_with_an_existing_leak(self):
        row = self.rows[4]
        row["forbidden"] = ["old", "retired"]
        row["before"]["context"] = [row["target"], "old"]
        row["after"]["context"] = [row["target"], "old", "retired"]
        row["after"]["input_hash"] = "new-context"
        self.assertEqual(compare(row)["regressed"], ["Stale context"])
        self.assertEqual(compare(row)["new_leaked_ids"], ["retired"])

    def test_replacing_one_conflict_with_another(self):
        row = self.rows[4]
        row["forbidden"] = ["old", "retired"]
        row["before"]["ranked"] = [["old", 0.9], [row["target"], 0.8]]
        row["after"]["ranked"] = [["retired", 0.8], [row["target"], 0.8]]
        self.assertEqual(compare(row)["regressed"], ["Retrieval conflict"])
        self.assertEqual(compare(row)["new_conflicts"], ["retired"])

    def test_removing_or_reordering_leaks_does_not_add_one(self):
        row = self.rows[4]
        row["forbidden"] = ["old", "retired"]
        row["before"]["context"] = [row["target"], "old", "retired"]
        for leaks in (["retired", "old"], ["retired"], []):
            row["after"]["context"] = [row["target"], *leaks]
            row["after"]["input_hash"] = "new-context"
            self.assertEqual(compare(row)["regressed"], [])
