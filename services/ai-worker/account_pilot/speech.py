"""Find explicit spoken calls to action in the part of an account feed already captured.

Times refer to the capture's continuous 16 kHz mono PCM clock. Attribution to
the creator requires operator review: neither ASR nor an account label proves
who spoke. This module never reads feed URLs or contacts a service in replay.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from http.client import HTTPSConnection, HTTPException
import json
from math import ceil, floor, isfinite
import os
from unicodedata import normalize
from urllib.parse import urlencode

RATE = 16_000
WINDOW = 6
STEP = 3
MAX_BODY = 64 * 1024
MAX_QUOTE = 180
TIMEOUT = 5


class SpeechError(RuntimeError):
    """Safe to display: provider secrets, raw responses and URLs are omitted."""


def _token(s):
    # Deepgram's word list normally strips punctuation. Normalize curly
    # apostrophes, accents and spelling case in both requests and results.
    plain = normalize("NFKD", s.casefold())
    return "".join(c for c in plain if c.isalnum())


def _parts(s):
    return tuple(_token(t) for t in s.split() if _token(t))


@dataclass(frozen=True)
class _Word:
    text: str
    token: str
    start: float
    end: float

    @property
    def mid(self):
        return (self.start + self.end) / 2


def _parse_words(rows, offset=0., limit=float("inf")):
    if not isinstance(rows, (list, tuple)) or len(rows) > 20_000:
        raise ValueError("Invalid timestamped words.")
    result = []
    previous = -1.
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid timestamped word.")
        word, start, end = row.get("word"), row.get("start"), row.get("end")
        if (not isinstance(word, str) or len(word) > 80 or not word.strip()
                or not word.isprintable() or len(word.strip().split()) != 1
                or type(start) not in (int, float) or type(end) not in (int, float)
                or not isfinite(start) or not isfinite(end)
                or not 0 <= start < end <= limit + .01 or start < previous):
            raise ValueError("Invalid timestamped word.")
        previous = start
        if _token(word):
            result.append(_Word(word.strip(), _token(word), offset + start, offset + min(end, limit)))
    return result


def _transcribe(key, language, pcm):
    params = urlencode(dict(model="nova-3", language=language, encoding="linear16",
                            sample_rate=RATE, channels=1, punctuate="false"))
    # Fixed origin and no redirects: a provider or response cannot select a
    # second URL for the audio or Authorization header. No retries with audio.
    conn = HTTPSConnection("api.deepgram.com", timeout=TIMEOUT)
    try:
        conn.request("POST", "/v1/listen?" + params, pcm,
                     {"Authorization": "Token " + key, "Content-Type": "application/octet-stream"})
        response = conn.getresponse()
        if response.status != 200:
            raise SpeechError("Speech provider rejected the transcription request.")
        body = response.read(MAX_BODY + 1)
        if len(body) > MAX_BODY:
            raise SpeechError("Speech provider response exceeded the size limit.")
        rows = json.loads(body)["results"]["channels"][0]["alternatives"][0]["words"]
        return _parse_words(rows, limit=len(pcm) / (2 * RATE))
    except (ValueError, TypeError, KeyError, IndexError, OSError, HTTPException):
        raise SpeechError("Speech provider unavailable or returned invalid word timings.") from None
    finally:
        conn.close()


def _stitch(previous, incoming, offset):
    """Overlapping ASR calls can return the same word with slightly different times."""
    if not previous:
        return incoming
    if not incoming:
        return previous
    middle = offset + (WINDOW - STEP) / 2
    # Retain prior context up to one word seen in both windows. Matching near
    # overlap center avoids using an ambiguous partial word right at an edge.
    anchors = [(abs(p.mid - middle) + abs(p.mid - n.mid), i, j)
               for i, p in enumerate(previous) if p.mid >= offset - .25
               for j, n in enumerate(incoming) if n.mid < offset + WINDOW - STEP + .25
               if p.token == n.token and abs(p.mid - n.mid) <= .45]
    if anchors:
        _, i, j = min(anchors)
        return previous[:i] + incoming[j:]
    if previous[-1].end <= incoming[0].start:
        return previous + incoming
    return [w for w in previous if w.mid < middle] + [w for w in incoming if w.mid >= middle]


HACKSTAGE_CTA = "Intră pe linkul din bio pentru hackathonul Hackstage!"


_BUILTINS = (
    HACKSTAGE_CTA,
    "use code hypeup at checkout", "use the code hypeup at checkout", "use my code hypeup",
    "use code hypeup", "use the code hypeup", "use promo code hypeup", "use discount code hypeup",
    "folositi codul hypeup", "foloseste codul hypeup", "utilizati codul hypeup",
    "click the link in my bio", "click the link in the description", "subscribe to my channel",
    "follow me on twitch", "follow me on instagram", "check out the link below",
    "accesati linkul din bio", "intra pe linkul din bio", "abonați-vă la canal", "abonați vă la canal",
)
_CODE_PREFIXES = tuple(_parts(x) for x in ("use code", "use the code", "use my code",
    "use promo code", "use discount code", "folositi codul", "foloseste codul", "utilizati codul"))
_NEGATION = set("nu nici fara not dont never cannot cant wont shouldnt didnt doesnt isnt no avoid stop if daca".split())
_INVALID = {"invalid", "expired", "expirat", "expirata", "gresit", "fake", "invalidated", "fals"}
_REPORTED = set("said says quoted quoting pretend example exemplu spus zice".split())


@lru_cache(maxsize=64)
def _patterns(custom):
    # Some ASR passes spell the same brand as two words. Match both but keep
    # the words actually returned in the evidence, including original accents.
    phrases = (custom,) if custom is not None else _BUILTINS
    variants = set()
    for phrase in phrases:
        tokens = _parts(phrase)
        variants.add(tokens)
        for brand, split in (("hypeup", ("hype", "up")), ("hackstage", ("hack", "stage"))):
            if brand in tokens:
                variants.add(tuple(v for t in tokens for v in (split if t == brand else (t,))))
    return sorted(variants, key=lambda p: (-len(p), p))


def _eligible(words, i, j):
    # Reject timestamp gaps that could join unrelated fragments.
    if any(words[k+1].start - words[k].end > 1.0 for k in range(i, j-1)):
        return False
    context = []
    for k in range(i-1, max(-1, i-7), -1):
        if words[k+1].start - words[k].end > 1.:
            break
        context.append(words[k].token)
    if any(t in _NEGATION | _REPORTED for t in context):
        return False
    after = tuple(w.token for w in words[j:j+5] if w.start - words[j-1].end <= 1.5)
    return not any(t in _NEGATION | _INVALID for t in after)


class CTASelector:
    """Consume contiguous complete seconds. No flush or candidates from future media."""

    def __init__(self, *, mode, provider, replay_words=None, phrase=None, language="multi"):
        if mode not in ("demo", "replay", "live") or provider not in ("deepgram", "replay"):
            raise ValueError("Invalid speech mode or provider.")
        if language not in ("multi", "en", "ro"):
            raise ValueError("Speech language must be en, ro or multi.")
        if phrase is not None and (not isinstance(phrase, str) or len(phrase) > 160
                                   or not phrase.isprintable() or not 2 <= len(_parts(phrase)) <= 14):
            raise ValueError("Use a short CTA phrase of 2–14 words.")
        if provider == "replay" and mode == "live":
            raise ValueError("Timestamped replay labels cannot be used on live media.")
        if provider == "replay" and replay_words is None:
            raise ValueError("Replay needs explicitly labeled timestamped words.")
        if provider == "deepgram" and replay_words is not None:
            raise ValueError("Cannot combine provider transcription with replay labels.")
        self._labels = deque(_parse_words(replay_words)) if provider == "replay" else None
        self._key = None
        if provider == "deepgram":
            self._key = os.environ.get("DEEPGRAM_API_KEY")
            if not self._key or not self._key.isascii() or not self._key.isprintable():
                raise SpeechError("Set DEEPGRAM_API_KEY to enable the requested transcription provider.")
        self._language = language
        self._patterns = _patterns(phrase)
        self._accept_alphanumeric_codes = phrase is None
        self._source = "labeled_replay" if provider == "replay" else "deepgram_nova3"
        self._pcm = deque(maxlen=WINDOW)
        self._words = []
        self._next = 0
        self._processed = 0
        self._last_end = 0

    def feed(self, start_sec, pcm):
        if start_sec != self._next or not isinstance(pcm, bytes) or len(pcm) != RATE * 2:
            raise ValueError("Supply one complete contiguous second of mono 16 kHz PCM.")
        self._next += 1
        now = self._next
        if self._labels is not None:
            while self._labels and self._labels[0].end <= now:
                self._words.append(self._labels.popleft())
            self._processed = now
        else:
            self._pcm.append(pcm)
            if now >= WINDOW and (now - WINDOW) % STEP == 0:
                zero = now - WINDOW
                words = [_Word(w.text, w.token, zero + w.start, zero + w.end)
                         for w in _transcribe(self._key, self._language, b"".join(self._pcm))]
                self._words = _stitch(self._words, words, zero)
                self._processed = now
        self._words = [w for w in self._words if w.end >= now - 22]
        words = self._words
        tokens = tuple(w.token for w in words)
        cuts = []
        for i, w in enumerate(words):
            if w.start < self._last_end:
                continue
            patterns = self._patterns
            if self._accept_alphanumeric_codes:
                # A spoken coupon transcribed as SAVE20 provides a concrete
                # object for the imperative; do not treat any common next
                # word ("use code at ...") as an identifier. Other codes can
                # be supplied as an exact configured phrase.
                for prefix in _CODE_PREFIXES:
                    k = i + len(prefix)
                    if tokens[i:k] == prefix and k < len(tokens):
                        code = tokens[k]
                        if any(c.isalpha() for c in code) and any(c.isdigit() for c in code):
                            action = prefix + (code,)
                            patterns = [action + ("at", "checkout"), action, *patterns]
                            break
            for p in patterns:
                j = i + len(p)
                remaining = tokens[i:j]
                if remaining != p:
                    # A complete generic CTA may introduce a longer call naming
                    # the event. Let a still-arriving matching suffix finish.
                    if (j > len(tokens) and len(remaining) >= 2 and p[:len(remaining)] == remaining
                            and self._processed - words[-1].end <= 1.5):
                        break
                    continue
                if not _eligible(words, i, j):
                    break
                quote = " ".join(v.text for v in words[i:j])
                if len(quote) > MAX_QUOTE:
                    break  # do not truncate evidence or expose surrounding transcript
                tail = words[j-1].end
                lo = max(self._last_end, 0, floor(w.start)-3)
                hi = max(lo+7, ceil(tail)+2)
                # Wait for both an actual video tail and a little following ASR
                # context, so "use code HYPEUP ... doesn't work" isn't a CTA.
                if hi > now or tail+1.5 > self._processed or hi-lo > 15:
                    break
                self._last_end = hi
                cuts.append(dict(start_sec=lo, end_sec=hi, speech_start_sec=round(w.start, 3),
                                 speech_end_sec=round(tail, 3), quote=quote,
                                 speech_source=self._source))
                break
        return cuts
