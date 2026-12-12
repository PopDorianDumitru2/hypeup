"""Causal acoustic candidates on one continuous PCM stream. No semantic labels."""

from __future__ import annotations

from collections import deque
from math import inf, isfinite, log10
from statistics import median
from struct import iter_unpack


def pcm16le_dbfs(pcm: bytes) -> float:
    """RMS dBFS of exactly one second of 16 kHz mono s16le; silence is -inf."""
    samples = 16_000
    if len(pcm) != 2 * samples:
        raise ValueError("expected exactly 32000 bytes of mono 16 kHz s16le")
    energy = sum(x * x for x, in iter_unpack("<h", pcm))
    return 10 * log10(energy / (samples * 32768**2)) if energy else -inf


class PeakSelector:
    """Suggest a 9–15s [start,end) range after a transient shows recovery.

    Feed one complete second at a time. Index zero is the start of the supplied
    audio, not wall time. Start a new instance on a gap or timestamp reset.
    Keep four seconds before the onset. A short peak gets four more seconds
    after its onset bin; a longer burst may use up to ten to show a fall.
    Returned ranges never overlap. Silence advances the clock; invalid levels
    raise ValueError without advancing it. No flush: partial tails aren't clips.
    """

    def __init__(self) -> None:
        self._recent: deque[float] = deque(maxlen=12)
        self._seconds = 0
        self._last_end = 0
        self._trigger: int | None = None
        self._peak = self._background = 0.0

    def feed(self, level_db: float) -> tuple[float, float] | None:
        """Consume the RMS dBFS for the next one-second bin; return a ready cut."""
        if level_db != -inf and (not isfinite(level_db) or level_db > 0):
            raise ValueError("expected RMS dBFS <= 0 or -inf for digital silence")
        level = max(-96.0, level_db)
        i = self._seconds  # incoming interval is [i, i+1)
        self._seconds += 1
        cut = None

        if self._trigger is not None:
            self._peak = max(self._peak, level)
            age = i - self._trigger
            if age >= 4:
                # Wait for a fall. The latest acceptable recovery bin gives
                # four seconds of preroll, ten loud bins and one recovery bin.
                fall = max(6.0, (self._peak - self._background) / 2)
                if level <= self._peak - fall:
                    self._last_end = i + 1
                    cut = float(self._trigger - 4), float(self._last_end)
                    self._trigger = None
                elif age == 10:
                    self._trigger = None  # still loud at the 15s export limit
        elif len(self._recent) >= 4 and i - 4 >= self._last_end:
            background = median(self._recent)
            # Require an audible bin, a rise above its recent surroundings,
            # and a distinct onset. A steady plateau won't repeatedly rearm.
            if level >= -44 and level >= background + 8 and level >= self._recent[-1] + 4:
                self._trigger = i
                self._background = background
                self._peak = level

        self._recent.append(level)
        return cut
