import unittest

from resolve import (
    CLEAR, ENGLISH, GREEK, HOME, LANGUAGE, WORK, WORK_ENGLISH,
    check, merge, newest_only, replace_with_backup, resolve, winner,
)


class PreferenceLog(unittest.TestCase):
    def test_expired_override_falls_back(self):
        log = [GREEK, ENGLISH]
        self.assertEqual(resolve(log, 7, HOME, LANGUAGE), "English")
        self.assertEqual(resolve(log, 8, HOME, LANGUAGE), "Greek")
        self.assertEqual(resolve(log, 9, HOME, LANGUAGE), "Greek")
        self.assertIsNone(newest_only(log, 9, LANGUAGE))
        self.assertEqual(newest_only(log, 9, LANGUAGE, honour_expiry=False), "English")

    def test_clear_beats_older_backup(self):
        log = [GREEK, ENGLISH, CLEAR]
        self.assertIsNone(resolve(log, 9, HOME, LANGUAGE))
        self.assertEqual(winner(log, 9, HOME, LANGUAGE)["id"], "c")
        restored = replace_with_backup([GREEK])
        self.assertEqual(resolve(restored, 9, HOME, LANGUAGE), "Greek")
        self.assertIsNone(resolve(merge(log, [GREEK]), 9, HOME, LANGUAGE))

    def test_merge_keeps_a_clear_the_backup_never_saw(self):
        merged = merge([GREEK, CLEAR], [GREEK])
        self.assertEqual([rev["id"] for rev in merged], ["g", "c"])

    def test_same_day_clear_survives_an_older_restored_set(self):
        greek = dict(GREEK, start=6)
        clear = dict(CLEAR, start=6)
        self.assertIsNone(resolve([greek, clear], 9, HOME, LANGUAGE))
        restored = merge([clear], [greek])
        self.assertEqual([rev["id"] for rev in restored], ["g", "c"])
        self.assertIsNone(resolve(restored, 9, HOME, LANGUAGE))

    def test_context_does_not_leak(self):
        log = [GREEK, WORK_ENGLISH]
        self.assertEqual(resolve(log, 3, HOME, LANGUAGE), "Greek")
        self.assertEqual(resolve(log, 3, WORK, LANGUAGE), "English")
        self.assertEqual(newest_only(log, 3, LANGUAGE), "English")

    def test_later_set_after_a_clear(self):
        again = {"id": "g2", "key": LANGUAGE, "context": HOME, "start": 10,
                 "expiry": None, "value": "Greek"}
        log = [GREEK, CLEAR, again]
        self.assertIsNone(resolve(log, 9, HOME, LANGUAGE))
        self.assertEqual(resolve(log, 10, HOME, LANGUAGE), "Greek")

    def test_wildcard_loses_to_a_later_specific_context(self):
        broad = {"id": "all", "key": LANGUAGE, "context": "*", "start": 1,
                 "expiry": None, "value": "Greek"}
        home = {"id": "home-en", "key": LANGUAGE, "context": HOME, "start": 4,
                "expiry": None, "value": "English"}
        self.assertEqual(resolve([broad, home], 4, HOME, LANGUAGE), "English")
        self.assertEqual(resolve([broad, home], 4, WORK, LANGUAGE), "Greek")

    def test_rejects_a_bad_log(self):
        with self.assertRaises(ValueError):
            check([GREEK, dict(GREEK)])
        broken = dict(ENGLISH, expiry=5)
        with self.assertRaises(ValueError):
            resolve([broken], 6, HOME, LANGUAGE)
        with self.assertRaises(ValueError):
            resolve([GREEK], True, HOME, LANGUAGE)

    def test_no_expiry_field_means_permanent(self):
        base = dict(GREEK)
        del base["expiry"]
        self.assertEqual(resolve([base, ENGLISH], 8, HOME, LANGUAGE), "Greek")
        self.assertEqual(newest_only([base], 8, LANGUAGE), "Greek")
