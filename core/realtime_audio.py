from __future__ import annotations

from threading import Lock
import time

import numpy as np
from av import AudioFrame
from streamlit_webrtc import AudioProcessorBase

from core.audio_analysis import ChordAnalysis, analyze_chord_audio
from core.chords import Chord


class ChordAudioProcessor(AudioProcessorBase):
    def __init__(self, chords: tuple[Chord, ...]) -> None:
        self._chords = chords
        self._lock = Lock()
        self._samples = np.empty(0, dtype=np.float32)
        self._sample_rate = 0
        self._last_analysis_at = 0.0
        self._last_candidate: str | None = None
        self._candidate_streak = 0
        self._latest = ChordAnalysis(status="warming")

    def recv(self, frame: AudioFrame) -> AudioFrame:
        self._append_frame(frame)
        return frame

    async def recv_queued(self, frames: list[AudioFrame]) -> list[AudioFrame]:
        for frame in frames:
            self._append_frame(frame)
        return frames

    def snapshot(self) -> ChordAnalysis:
        with self._lock:
            return self._latest

    def _append_frame(self, frame: AudioFrame) -> None:
        sample_rate = int(frame.sample_rate)
        channel_count = len(frame.layout.channels)
        if sample_rate <= 0:
            raise ValueError("O frame recebido não tem taxa de amostragem válida.")
        if channel_count <= 0:
            raise ValueError("O frame recebido não informa canais de áudio.")

        raw_samples = frame.to_ndarray()
        if frame.format.is_planar:
            channel_samples = raw_samples.reshape(channel_count, -1)
            mono_samples = channel_samples.astype(np.float32).mean(axis=0)
        else:
            if raw_samples.size % channel_count != 0:
                raise ValueError("O frame de áudio tem uma quantidade inválida de amostras.")
            channel_samples = raw_samples.reshape(-1, channel_count)
            mono_samples = channel_samples.astype(np.float32).mean(axis=1)

        if np.issubdtype(raw_samples.dtype, np.integer):
            limits = np.iinfo(raw_samples.dtype)
            mono_samples /= float(max(abs(limits.min), limits.max))
        if not np.all(np.isfinite(mono_samples)):
            raise ValueError("O frame de áudio contém valores não finitos.")

        now = time.monotonic()
        analysis_samples: np.ndarray | None = None
        with self._lock:
            if sample_rate != self._sample_rate:
                self._samples = np.empty(0, dtype=np.float32)
                self._sample_rate = sample_rate
                self._last_analysis_at = 0.0

            self._samples = np.concatenate((self._samples, mono_samples))
            maximum_samples = int(sample_rate * 0.65)
            if self._samples.size > maximum_samples:
                self._samples = self._samples[-maximum_samples:]

            enough_audio = self._samples.size >= int(sample_rate * 0.32)
            ready_to_analyze = now - self._last_analysis_at >= 0.18
            if enough_audio and ready_to_analyze:
                analysis_samples = self._samples.copy()
                self._last_analysis_at = now

        if analysis_samples is None:
            return

        result = analyze_chord_audio(analysis_samples, sample_rate, self._chords)
        with self._lock:
            if result.status == "detected":
                if result.symbol == self._last_candidate:
                    self._candidate_streak += 1
                else:
                    self._last_candidate = result.symbol
                    self._candidate_streak = 1

                if self._candidate_streak < 2:
                    self._latest = ChordAnalysis(
                        status="warming",
                        rms=result.rms,
                        updated_at=now,
                    )
                    return
            else:
                self._last_candidate = None
                self._candidate_streak = 0

            self._latest = ChordAnalysis(
                status=result.status,
                symbol=result.symbol,
                score=result.score,
                margin=result.margin,
                rms=result.rms,
                updated_at=now,
            )
