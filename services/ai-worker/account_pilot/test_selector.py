import math
import struct
import unittest

if __package__:
    from .selector import PeakSelector, pcm16le_dbfs
else:
    from selector import PeakSelector, pcm16le_dbfs


def replay(levels):
    detector = PeakSelector()
    return [(end, cut) for end, db in enumerate(levels, start=1)
            if (cut := detector.feed(db)) is not None]


class PeakSelectorTest(unittest.TestCase):
    def test_returns_only_after_four_full_seconds_of_postroll(self):
        levels = [-40] * 6 + [-14] + [-38] * 4
        self.assertEqual(replay(levels[:-1]), [])
        self.assertEqual(replay(levels), [(11, (2.0, 11.0))])

    def test_startup_silence_and_stationary_or_inaudible_input(self):
        self.assertEqual(replay([-14] * 3 + [-40] * 10), [])  # no preroll
        self.assertEqual(replay([-math.inf] * 60 + [-61] + [-math.inf] * 8), [])
        self.assertEqual(replay([-math.inf] * 10 + [-13] * 90 + [-40] * 20), [])

    def test_ten_second_fixture_burst_waits_for_recovery_then_exports(self):
        levels = [-43] * 20 + [-9] * 10
        self.assertEqual(replay(levels), [])
        self.assertEqual(replay(levels + [-43] * 18), [(31, (16.0, 31.0))])

    def test_recovery_after_export_limit_does_not_resurrect_old_onset(self):
        levels = [-43] * 20 + [-9] * 11 + [-43] * 15
        self.assertEqual(replay(levels), [])

    def test_overlap_is_suppressed_and_later_distinct_burst_survives(self):
        levels = [-42] * 30
        # First cut [2,11). t=13 would start a new cut at 9s, overlapping
        # two seconds. A later burst is eligible once its full preroll fits.
        for i in (6, 13, 21):
            levels[i] = -12
        self.assertEqual(replay(levels), [(11, (2.0, 11.0)), (26, (17.0, 26.0))])

    def test_clearly_audible_transient_after_silence_can_be_a_candidate(self):
        self.assertEqual(replay([-math.inf] * 4 + [-16] + [-math.inf] * 4),
                         [(9, (0.0, 9.0))])

    def test_bad_levels_do_not_shift_source_time(self):
        detector = PeakSelector()
        for db in (math.nan, math.inf, 0.1):
            with self.assertRaises(ValueError):
                detector.feed(db)
        values = [detector.feed(x) for x in [-39] * 4 + [-11, -25, -40, -39, -39]]
        self.assertEqual(values, [None] * 8 + [(0.0, 9.0)])

    def test_pcm_signed_little_endian_energy_and_silence(self):
        self.assertEqual(pcm16le_dbfs(bytes(32000)), -math.inf)
        self.assertAlmostEqual(pcm16le_dbfs(struct.pack("<hh", 16384, -16384) * 8000),
                               -6.0205999, places=6)
        self.assertEqual(pcm16le_dbfs(struct.pack("<h", -32768) * 16000), 0.0)
        for malformed in (b"", bytes(31999), bytes(32002)):
            with self.assertRaises(ValueError):
                pcm16le_dbfs(malformed)


if __name__ == "__main__":
    unittest.main()
