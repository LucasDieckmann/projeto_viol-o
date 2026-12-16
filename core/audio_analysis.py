from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

from core.chords import Chord


OPEN_STRING_MIDI = (40, 45, 50, 55, 59, 64)
PITCH_CLASS_COUNT = 12
MIN_WINDOW_SECONDS = 0.32
MIN_SIGNAL_RMS = 0.002
MIN_CHORD_SCORE = 0.35
MIN_CHORD_MARGIN = 0.16

DetectionStatus = Literal["warming", "silent", "uncertain", "detected"]


@dataclass(frozen=True)
class ChordAnalysis:
    status: DetectionStatus
    symbol: str | None = None
    score: float = 0.0
    margin: float = 0.0
    rms: float = 0.0
    updated_at: float = 0.0


def _peak_near_frequency(
    spectrum: np.ndarray,
    frequency: float,
    bin_width: float,
) -> float:
    center_bin = int(round(frequency / bin_width))
    radius = max(1, int(round(frequency * 0.012 / bin_width)))
    lower = max(0, center_bin - radius)
    upper = min(spectrum.size, center_bin + radius + 1)
    if lower >= upper:
        return 0.0
    return float(np.max(spectrum[lower:upper]))


def _chord_pitch_classes(chord: Chord) -> tuple[int, ...]:
    pitch_classes = {
        (open_midi + fret) % PITCH_CLASS_COUNT
        for open_midi, fret in zip(OPEN_STRING_MIDI, chord.frets)
        if fret is not None
    }
    return tuple(sorted(pitch_classes))


def analyze_chord_audio(
    samples: np.ndarray,
    sample_rate: int,
    chords: tuple[Chord, ...],
) -> ChordAnalysis:
    if sample_rate <= 0:
        raise ValueError("A taxa de amostragem precisa ser positiva.")
    if not chords:
        raise ValueError("A análise precisa receber ao menos um acorde.")

    signal = np.asarray(samples, dtype=np.float32)
    if signal.ndim != 1:
        raise ValueError("O áudio precisa ser mono e ter uma dimensão.")
    if not np.all(np.isfinite(signal)):
        raise ValueError("O áudio contém valores não finitos.")
    if signal.size < int(sample_rate * MIN_WINDOW_SECONDS):
        return ChordAnalysis(status="warming")

    signal = signal - np.mean(signal)
    rms = float(np.sqrt(np.mean(np.square(signal))))
    if rms < MIN_SIGNAL_RMS:
        return ChordAnalysis(status="silent", rms=rms)

    window = np.hanning(signal.size)
    spectrum = np.abs(np.fft.rfft(signal * window))
    peak = float(np.max(spectrum))
    if peak <= 0:
        return ChordAnalysis(status="silent", rms=rms)
    spectrum /= peak

    bin_width = sample_rate / signal.size
    pitch_class_strength = np.zeros(PITCH_CLASS_COUNT, dtype=np.float32)
    for midi_note in range(OPEN_STRING_MIDI[0], 85):
        fundamental = 440.0 * 2.0 ** ((midi_note - 69) / 12.0)
        fundamental_strength = _peak_near_frequency(
            spectrum,
            fundamental,
            bin_width,
        )
        second_harmonic = _peak_near_frequency(
            spectrum,
            fundamental * 2,
            bin_width,
        )
        third_harmonic = _peak_near_frequency(
            spectrum,
            fundamental * 3,
            bin_width,
        )
        note_strength = (
            fundamental_strength
            + 0.22 * second_harmonic
            + 0.08 * third_harmonic
        )
        pitch_class_strength[midi_note % PITCH_CLASS_COUNT] = max(
            pitch_class_strength[midi_note % PITCH_CLASS_COUNT],
            note_strength,
        )

    strongest_pitch = float(np.max(pitch_class_strength))
    if strongest_pitch <= 0:
        return ChordAnalysis(status="uncertain", rms=rms)
    pitch_class_strength /= strongest_pitch

    ranked: list[tuple[float, str, int]] = []
    for chord in chords:
        expected = _chord_pitch_classes(chord)
        expected_strengths = [float(pitch_class_strength[pitch]) for pitch in expected]
        supported_notes = sum(strength >= 0.30 for strength in expected_strengths)
        unexpected_strengths = sorted(
            (
                float(pitch_class_strength[pitch])
                for pitch in range(PITCH_CLASS_COUNT)
                if pitch not in expected
            ),
            reverse=True,
        )[:2]
        unexpected_average = (
            float(np.mean(unexpected_strengths)) if unexpected_strengths else 0.0
        )
        score = float(np.mean(expected_strengths) - 0.45 * unexpected_average)
        ranked.append((score, chord.symbol, supported_notes))

    ranked.sort(reverse=True)
    best_score, best_symbol, supported_notes = ranked[0]
    second_score = ranked[1][0] if len(ranked) > 1 else 0.0
    margin = best_score - second_score
    expected_note_count = len(_chord_pitch_classes(
        next(chord for chord in chords if chord.symbol == best_symbol)
    ))

    if (
        supported_notes < expected_note_count
        or best_score < MIN_CHORD_SCORE
        or margin < MIN_CHORD_MARGIN
    ):
        return ChordAnalysis(
            status="uncertain",
            score=best_score,
            margin=margin,
            rms=rms,
        )

    return ChordAnalysis(
        status="detected",
        symbol=best_symbol,
        score=best_score,
        margin=margin,
        rms=rms,
    )
