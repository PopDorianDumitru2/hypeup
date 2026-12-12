import json
import os
import unittest
from unittest.mock import MagicMock, patch

from account_pilot.speech import CTASelector, HACKSTAGE_CTA, MAX_BODY, MAX_QUOTE, RATE, SpeechError, TIMEOUT, _transcribe


BLOCK = b"\0" * (2 * RATE)


def words(text, start=3., step=.34):
    return [dict(word=w, start=start+i*step, end=start+i*step+.24) for i,w in enumerate(text.split())]


def collect(selector, seconds, at=0):
    return [(i+1, cut) for i in range(at, seconds) for cut in selector.feed(i, BLOCK)]


def response(items, status=200):
    obj = MagicMock()
    obj.status = status
    obj.read.return_value = json.dumps({"results":{"channels":[{"alternatives":[{"words":items}]}]}}).encode()
    return obj


class SpeechTests(unittest.TestCase):
    def test_replay_is_causal_and_quotes_observed_words(self):
        s = CTASelector(mode="demo", provider="replay", replay_words=words("Salut folosiți codul HYPEUP",4.))
        self.assertEqual(collect(s, 7), [])
        cuts = collect(s, 17, at=7)
        self.assertEqual(len(cuts), 1)
        ready, cut = cuts[0]
        self.assertEqual((cut["quote"],cut["speech_source"]), ("folosiți codul HYPEUP","labeled_replay"))
        self.assertGreaterEqual(ready, cut["end_sec"])
        self.assertLess(cut["start_sec"], cut["speech_start_sec"])
        self.assertLess(cut["speech_end_sec"], cut["end_sec"])
        self.assertTrue(7 <= cut["end_sec"]-cut["start_sec"] <= 15)

    def test_overlap_calls_return_one_verified_cross_boundary_quote(self):
        items = words("use code hype up at checkout", 5.2, step=.46)
        def slice_words(offset):
            return [dict(word=v["word"], start=round(v["start"]-offset+.02, 3),
                         end=round(v["end"]-offset+.02, 3)) for v in items
                    if v["start"] >= offset and v["end"]+.02 <= offset+6]
        replies = [response(slice_words(offset)) for offset in (0,3,6,9)]
        with patch.dict(os.environ, {"DEEPGRAM_API_KEY":"fixture-value"}), patch(
                "account_pilot.speech.HTTPSConnection") as net:
            conn = net.return_value
            conn.getresponse.side_effect = replies
            cuts = collect(CTASelector(mode="live", provider="deepgram"), 15)
            self.assertEqual(len(cuts), 1)
            ready, cut = cuts[0]
            self.assertEqual(cut["quote"], "use code hype up at checkout")
            self.assertEqual(cut["speech_source"], "deepgram_nova3")
            self.assertLess(ready, 15)
            self.assertTrue(7 <= cut["end_sec"]-cut["start_sec"] <= 15)
            self.assertEqual(conn.request.call_count, 4)
            method, path, packet, headers = conn.request.call_args.args
            self.assertEqual((method, len(packet)), ("POST", 6*len(BLOCK)))
            self.assertIn("sample_rate=16000", path)
            self.assertIn("model=nova-3", path)
            self.assertEqual(headers["Authorization"], "Token fixture-value")
            net.assert_called_with("api.deepgram.com", timeout=TIMEOUT)
            replies[0].read.assert_called_once_with(MAX_BODY+1)

    def test_abstain_negative_incomplete_quoted_and_gapped(self):
        for text in ["do not use code HYPEUP","don't use code HYPEUP","nu folosiți codul HYPEUP",
                     "use code","use code HYPEUP does not work","folositi codul HYPEUP expirat",
                     "as an example use code HYPEUP","the code HYPEUP","folositi codul"]:
            with self.subTest(text=text):
                self.assertEqual(collect(CTASelector(mode="replay", provider="replay",
                                            replay_words=words(text)), 18), [])
        broken = words("use code") + words("HYPEUP", 8.)
        self.assertEqual(collect(CTASelector(mode="replay", provider="replay", replay_words=broken), 17), [])

    def test_hackstage_full_line_and_only_the_observed_words(self):
        generic = "Intră pe linkul din bio"
        for spoken, expected, step in (
            (HACKSTAGE_CTA, HACKSTAGE_CTA, .8),
            ("Intră pe link-ul din bio pentru hackathonul Hack Stage!",
             "Intră pe link-ul din bio pentru hackathonul Hack Stage!", .84),
            (generic, generic, .44),
            (generic + " pentru concurs", generic, .44),
            ("Nu " + HACKSTAGE_CTA, None, .4),
            (HACKSTAGE_CTA + " este greșit", None, .4),
        ):
            with self.subTest(spoken=spoken):
                rows = words("Salut " + spoken + " mulțumesc tuturor", 2.3, step=step)
                result = collect(CTASelector(mode="replay", provider="replay", replay_words=rows), 24)
                self.assertEqual([c["quote"] for _,c in result], [expected] if expected else [])
                if expected:
                    self.assertLessEqual(len(result[0][1]["quote"]), MAX_QUOTE)
                    self.assertEqual(result[0][1]["speech_source"], "labeled_replay")
                    target = len(expected.split())
                    self.assertAlmostEqual(result[0][1]["speech_end_sec"], rows[target]["end"], places=3)

    def test_overlong_raw_word_spelling_does_not_leak_or_fake_a_truncated_quote(self):
        # Normalized words match; excessive punctuation must not fill the UI or
        # cause a truncated fragment to be presented as complete evidence.
        rows = words(" ".join(w + "!"*40 for w in HACKSTAGE_CTA.split()))
        self.assertEqual(collect(CTASelector(mode="demo",provider="replay",replay_words=rows), 18), [])

    def test_specific_unconfigured_coupon_and_non_action(self):
        for line, expected in [("folosiți codul VARA20", 1), ("use promo code SUN10 at checkout", 1),
                               ("use code at checkout", 0), ("the code is SUN10", 0)]:
            with self.subTest(line=line):
                detected = collect(CTASelector(mode="replay", provider="replay", replay_words=words(line)), 16)
                self.assertEqual(len(detected), expected)
                if detected:
                    self.assertEqual(detected[0][1]["quote"], line)

    def test_custom_phrase_and_repeated_distinct_calls(self):
        rows = words("redeem WINTER today") + words("redeem WINTER today", 16.)
        cuts = collect(CTASelector(mode="replay", provider="replay", replay_words=rows,
                                   phrase="redeem WINTER today"), 26)
        self.assertEqual(len(cuts), 2)
        self.assertLessEqual(cuts[0][1]["end_sec"], cuts[1][1]["start_sec"])

    def test_cannot_spoof_live_with_sidecar_and_offline_never_connects(self):
        for values in [dict(mode="live",provider="replay",replay_words=[]),
                       dict(mode="live",provider="deepgram",replay_words=[]),
                       dict(mode="replay",provider="replay")]:
            with self.assertRaises(ValueError):
                CTASelector(**values)
        with patch.dict(os.environ, {}, clear=True), patch("account_pilot.speech.HTTPSConnection") as net:
            collect(CTASelector(mode="demo",provider="replay",replay_words=[]), 14)
            with self.assertRaisesRegex(SpeechError, "DEEPGRAM_API_KEY"):
                CTASelector(mode="live",provider="deepgram")
            net.assert_not_called()

    def test_provider_failure_is_bounded_and_safe_for_public_logs(self):
        for r in (response([],403),response([{"word":"bad","start":0,"end":100}])):
            with patch("account_pilot.speech.HTTPSConnection") as net:
                net.return_value.getresponse.return_value = r
                with self.assertRaises(SpeechError) as caught:
                    _transcribe("private-value","en",6*BLOCK)
                self.assertNotIn("private-value",str(caught.exception))
                self.assertNotIn("https",str(caught.exception))
                net.return_value.close.assert_called_once()
        r = response([])
        r.read.return_value = b"x"*(MAX_BODY+1)
        with patch("account_pilot.speech.HTTPSConnection") as net:
            net.return_value.getresponse.return_value = r
            with self.assertRaisesRegex(SpeechError,"size limit"):
                _transcribe("private-value","en",6*BLOCK)

    def test_requires_complete_ordered_pcm_and_words(self):
        with self.assertRaises(ValueError):
            CTASelector(mode="demo",provider="replay",replay_words=[{"word":"x","start":float("nan"),"end":6}])
        s = CTASelector(mode="demo",provider="replay",replay_words=[])
        for start,pcm in ((0,b""),(5,BLOCK)):
            with self.assertRaises(ValueError):
                s.feed(start,pcm)
        self.assertEqual(s.feed(0,BLOCK), [])


if __name__ == "__main__":
    unittest.main()
