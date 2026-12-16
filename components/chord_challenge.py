from __future__ import annotations

from html import escape
import json
import time

import streamlit as st
from streamlit.components.v1 import html as html_component
from streamlit_webrtc import (
    WebRtcMode,
    WebRtcStreamerContext,
    webrtc_streamer,
)

from core.audio_analysis import ChordAnalysis
from core.chords import Chord
from core.realtime_audio import ChordAudioProcessor


def _speak_feedback(message: str) -> None:
    safe_message = json.dumps(message, ensure_ascii=False)
    html_component(
        f"""
        <script>
        const message = {safe_message};
        if ("speechSynthesis" in window) {{
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(message);
            utterance.lang = "pt-BR";
            utterance.rate = 0.94;
            window.speechSynthesis.speak(utterance);
        }}
        </script>
        """,
        height=0,
    )


def _result_message(
    result: ChordAnalysis,
    target: Chord,
    chords_by_symbol: dict[str, Chord],
) -> tuple[str, str, str]:
    if result.status == "warming":
        return (
            "info",
            "Ouvindo… toque o acorde indicado e deixe as cordas soarem.",
            "",
        )
    if result.status == "silent":
        return (
            "info",
            "Ainda não ouvi um som claro. Toque o acorde uma vez, sem pressa.",
            "",
        )
    if result.status == "uncertain" or result.symbol is None:
        return (
            "warning",
            "Não consegui confirmar o acorde. Toque as cordas do desenho devagar e evite as marcadas X.",
            "O reconhecimento ainda está em fase experimental; ruído, ambiente e microfone podem afetar o resultado.",
        )

    detected = chords_by_symbol[result.symbol]
    if detected.symbol == target.symbol:
        return (
            "success",
            f"Boa! O acorde parece ser {detected.symbol} — {detected.name}, igual ao alvo.",
            f"Continue: mantenha a posição de {target.symbol} e repita quando estiver pronto.",
        )
    return (
        "error",
        f"Ainda não. O áudio parece mais com {detected.symbol} — {detected.name}; o acorde pedido é {target.symbol} — {target.name}.",
        "Compare a posição dos dedos com o diagrama e tente novamente. Se o som não estiver nítido, o resultado pode mudar.",
    )


@st.fragment(run_every=0.25)
def _render_live_feedback(
    stream_context: WebRtcStreamerContext[object, ChordAudioProcessor],
    target: Chord,
    chords_by_symbol: dict[str, Chord],
    voice_enabled: bool,
) -> None:
    processor = stream_context.audio_processor
    if processor is None:
        st.info("Preparando a análise do microfone…")
        return

    result = processor.snapshot()
    if result.updated_at and time.monotonic() - result.updated_at > 1.5:
        result = ChordAnalysis(status="warming")

    message_type, message, detail = _result_message(result, target, chords_by_symbol)
    if message_type == "success":
        st.success(message)
    elif message_type == "error":
        st.error(message)
    elif message_type == "warning":
        st.warning(message)
    else:
        st.info(message)

    if detail:
        st.caption(detail)

    if result.status == "silent":
        st.session_state.pop("last_spoken_chord_feedback", None)
    elif voice_enabled and result.status in {"uncertain", "detected"}:
        event_key = f"{target.symbol}:{result.status}:{result.symbol or ''}"
        if st.session_state.get("last_spoken_chord_feedback") != event_key:
            st.session_state["last_spoken_chord_feedback"] = event_key
            _speak_feedback(message)


def render_chord_challenge(
    chords: tuple[Chord, ...],
    target: Chord,
) -> None:
    chords_by_symbol = {chord.symbol: chord for chord in chords}

    with st.container(border=True):
        st.markdown(
            """
            <div class="challenge-heading">
                <span>PRÁTICA AO VIVO</span>
                <h3>Desafio de acordes</h3>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            (
                '<div class="challenge-target">'
                '<span class="challenge-target-label">ACORDE-ALVO</span>'
                f'<strong>{escape(target.symbol)}</strong>'
                f'<span>{escape(target.name)}</span>'
                "</div>"
            ),
            unsafe_allow_html=True,
        )
        st.caption(
            "Toque o acorde indicado. O sistema compara as notas captadas e só confirma "
            "quando há evidência suficiente."
        )
        st.caption(
            "O áudio é analisado pelo servidor desta aplicação, não é gravado e não é enviado a serviços externos."
        )
        voice_enabled = st.checkbox(
            "Falar o feedback em voz alta",
            value=True,
            key="chord_challenge_voice",
        )

        stream_context = webrtc_streamer(
            key="guitar-ai-chord-challenge",
            mode=WebRtcMode.SENDONLY,
            media_stream_constraints={"audio": True, "video": False},
            audio_processor_factory=lambda: ChordAudioProcessor(chords),
            async_processing=True,
            translations={
                "start": "Iniciar microfone",
                "stop": "Parar microfone",
                "select_device": "Selecionar dispositivo",
                "select_microphone": "Selecionar microfone",
                "media_api_not_available": "Este navegador não oferece suporte à captura de áudio.",
                "device_ask_permission": "Permita o acesso ao microfone para começar.",
                "device_not_available": "Nenhum microfone disponível.",
                "device_access_denied": "Acesso ao microfone negado. Verifique as permissões do navegador.",
            },
        )

        if stream_context.state.playing:
            _render_live_feedback(
                stream_context,
                target,
                chords_by_symbol,
                voice_enabled,
            )
        else:
            st.caption(
                "Inicie o microfone pelo controle acima. O navegador pedirá sua permissão."
            )
