import unittest

import numpy as np

from core.audio_analysis import analyze_chord_audio
from core.chords import load_chords


OPEN_STRING_MIDI = (40, 45, 50, 55, 59, 64)
SAMPLE_RATE = 48_000


def synthesize_chord(symbol: str, duration: float = 0.55) -> np.ndarray:
    chords = {chord.symbol: chord for chord in load_chords()}
    chord = chords[symbol]
    sample_count = int(SAMPLE_RATE * duration)
    times = np.arange(sample_count, dtype=np.float32) / SAMPLE_RATE
    signal = np.zeros(sample_count, dtype=np.float32)

    for string_index, fret in enumerate(chord.frets):
        if fret is None:
            continue
        midi_note = OPEN_STRING_MIDI[string_index] + fret
        frequency = 440.0 * 2.0 ** ((midi_note - 69) / 12.0)
        start = int(string_index * 0.018 * SAMPLE_RATE)
        note_times = times[: sample_count - start]
        signal[start:] += 0.18 * (
            np.sin(2 * np.pi * frequency * note_times)
            + 0.35 * np.sin(2 * np.pi * 2 * frequency * note_times)
            + 0.12 * np.sin(2 * np.pi * 3 * frequency * note_times)
        )

    noise = np.random.default_rng(42).normal(0, 0.0005, sample_count)
    return signal + noise.astype(np.float32)


class ChordAudioAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.chords = load_chords()

    def test_synthetic_strums_match_each_registered_chord(self) -> None:
        for chord in self.chords:
            with self.subTest(chord=chord.symbol):
                result = analyze_chord_audio(
                    synthesize_chord(chord.symbol),
                    SAMPLE_RATE,
                    self.chords,
                )
                self.assertEqual(result.status, "detected")
                self.assertEqual(result.symbol, chord.symbol)

    def test_silence_is_not_reported_as_a_chord(self) -> None:
        result = analyze_chord_audio(
            np.zeros(int(SAMPLE_RATE * 0.55), dtype=np.float32),
            SAMPLE_RATE,
            self.chords,
        )
        self.assertEqual(result.status, "silent")
        self.assertIsNone(result.symbol)

    def test_one_note_is_not_enough_evidence_for_a_chord(self) -> None:
        duration = 0.55
        times = np.arange(int(SAMPLE_RATE * duration), dtype=np.float32) / SAMPLE_RATE
        single_note = 0.18 * np.sin(2 * np.pi * 110.0 * times)

        result = analyze_chord_audio(single_note, SAMPLE_RATE, self.chords)

        self.assertNotEqual(result.status, "detected")
        self.assertIsNone(result.symbol)


if __name__ == "__main__":
    unittest.main()
