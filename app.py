from pathlib import Path

import streamlit as st

from components.chord_challenge import render_chord_challenge
from components.chord_diagram import render_chord_diagram
from core.chords import (
    FINGER_NAMES,
    STRING_ORDER,
    finger_placements,
    load_chords,
    search_chords,
)


st.set_page_config(
    page_title="Guitar AI",
    page_icon=":musical_note:",
    layout="wide",
    initial_sidebar_state="expanded",
)


def load_css() -> None:
    css_path = Path(__file__).parent / "assets" / "css" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


load_css()

with st.sidebar:
    st.markdown(
        """
        <div class="brand">
            <div class="brand-mark">G</div>
            <div>
                <div class="brand-name">Guitar AI</div>
                <div class="brand-subtitle">Professor virtual</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <nav class="side-nav" aria-label="Menu principal">
            <a class="nav-item active" href="#inicio">
                <span class="nav-dot"></span>
                <span>Inicio</span>
            </a>
            <a class="nav-item" href="#recursos">
                <span class="nav-dot"></span>
                <span>Recursos</span>
            </a>
            <a class="nav-item" href="#biblioteca">
                <span class="nav-dot"></span>
                <span>Acordes</span>
            </a>
            <a class="nav-item" href="#progresso">
                <span class="nav-dot"></span>
                <span>Meu progresso</span>
            </a>
        </nav>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="sidebar-card">
            <span class="sidebar-card-label">Nivel atual</span>
            <strong>Iniciante</strong>
        </div>
        """,
        unsafe_allow_html=True,
    )


st.markdown('<main id="inicio">', unsafe_allow_html=True)

st.markdown(
    """
    <section class="hero">
        <div class="hero-content">
            <span class="eyebrow">APRENDA NO SEU RITMO</span>
            <h1>Seu violao,<br><span>sua evolucao.</span></h1>
            <p>
                Um ambiente claro e guiado para conhecer acordes, praticar com seguranca
                e desenvolver sua tecnica passo a passo.
            </p>
        </div>
        <div class="hero-emblem" aria-hidden="true">
            <div class="emblem-rings"></div>
            <div class="emblem-string string-1"></div>
            <div class="emblem-string string-2"></div>
            <div class="emblem-string string-3"></div>
            <div class="emblem-string string-4"></div>
            <div class="emblem-string string-5"></div>
            <div class="emblem-string string-6"></div>
            <div class="emblem-neck"></div>
        </div>
    </section>
    """,
    unsafe_allow_html=True,
)

st.markdown('<section id="recursos" class="section">', unsafe_allow_html=True)
st.markdown('<div class="section-heading"><span>COMECE POR ONDE QUISER</span></div>', unsafe_allow_html=True)

col1, col2, col3 = st.columns(3, gap="medium")

with col1:
    st.markdown(
        """
        <article class="feature-card">
            <div class="feature-icon" aria-hidden="true">A</div>
            <h2>Biblioteca de acordes</h2>
            <p>Conheca novos acordes com diagramas claros e explicacoes para iniciantes.</p>
            <a class="card-action" href="#biblioteca">Explorar acordes</a>
        </article>
        """,
        unsafe_allow_html=True,
    )

with col2:
    st.markdown(
        """
        <article class="feature-card">
            <div class="feature-icon" aria-hidden="true">
                <span></span><span></span><span></span>
            </div>
            <h2>Exercicios guiados</h2>
            <p>Pratique uma habilidade por vez, com instrucoes objetivas e progressivas.</p>
            <button class="card-action" type="button" disabled>Em breve</button>
        </article>
        """,
        unsafe_allow_html=True,
    )

with col3:
    st.markdown(
        """
        <article class="feature-card">
            <div class="feature-icon" aria-hidden="true">♪</div>
            <h2>Aprenda musicas</h2>
            <p>Transforme cifras em aulas simples, organizadas e faceis de acompanhar.</p>
            <button class="card-action" type="button" disabled>Em breve</button>
        </article>
        """,
        unsafe_allow_html=True,
    )

st.markdown("</section>", unsafe_allow_html=True)

chords = load_chords()
chords_by_symbol = {chord.symbol: chord for chord in chords}

st.markdown('<section id="biblioteca" class="chord-library">', unsafe_allow_html=True)
st.markdown(
    """
    <div class="library-heading">
        <span class="eyebrow">PRATIQUE UM ACORDE POR VEZ</span>
        <h2>Biblioteca de acordes</h2>
        <p>Pesquise pela cifra ou pelo nome e consulte o diagrama antes de praticar.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.expander("Tutorial: o que significam os números e símbolos?", expanded=True):
    st.markdown(
        "Os números **dentro das bolinhas azuis** indicam qual dedo usar na mão "
        "que aperta as cordas (normalmente a esquerda):"
    )
    finger_columns = st.columns(4, gap="small")
    for finger_number, finger_name in FINGER_NAMES.items():
        with finger_columns[finger_number - 1]:
            st.markdown(
                (
                    '<div class="tutorial-finger-card">'
                    f'<span class="tutorial-finger-number">{finger_number}</span>'
                    f"<strong>{finger_name}</strong>"
                    "</div>"
                ),
                unsafe_allow_html=True,
            )
    st.caption(
        "No diagrama, os números à esquerda indicam as casas — não os dedos. "
        "X significa corda abafada; O significa corda solta. O polegar não é numerado."
    )
    st.info(
        "Exemplo no acorde A: o dedo 1 (indicador) fica na corda D, casa 2; "
        "o 2 (médio) na corda G, casa 2; e o 3 (anelar) na corda B, casa 2."
    )

search_query = st.text_input(
    "Pesquisar acorde",
    placeholder="Ex.: Am, Lá menor, C...",
    help="A pesquisa ignora maiúsculas e acentos.",
    key="chord_search",
)
matching_chords = search_chords(chords, search_query)

if not matching_chords:
    st.info("Nenhum acorde encontrado. Tente uma cifra como A, D, Em ou um nome como Lá menor.")
else:
    matching_symbols = [chord.symbol for chord in matching_chords]
    selected_symbol = st.selectbox(
        "Acorde para estudar",
        options=matching_symbols,
        format_func=lambda symbol: (
            f"{symbol} — {chords_by_symbol[symbol].name}"
        ),
        key="selected_chord",
    )
    selected_chord = chords_by_symbol[selected_symbol]

    diagram_column, instructions_column = st.columns([1, 1.15], gap="large")
    with diagram_column:
        st.markdown(
            (
                '<div class="chord-diagram-panel">'
                f"{render_chord_diagram(selected_chord)}"
                "</div>"
            ),
            unsafe_allow_html=True,
        )
        st.caption("As cordas estão na ordem E–A–D–G–B–e, da mais grave para a mais aguda.")

    with instructions_column:
        with st.container(border=True):
            st.markdown(f"### {selected_chord.symbol} · {selected_chord.name}")
            st.markdown("#### Posição dos dedos")
            placements = finger_placements(selected_chord)
            for placement in placements:
                string_number = 6 - STRING_ORDER.index(placement.string)
                st.markdown(
                    f"**{placement.finger} — {FINGER_NAMES[placement.finger]}:** "
                    f"corda {string_number} ({placement.string}), casa {placement.fret}."
                )
            st.caption(
                "Pressione com a ponta do dedo, logo atrás do traste, sem tocar "
                "nas cordas vizinhas."
            )

            open_strings = [
                string_name
                for string_name, fret in zip(STRING_ORDER, selected_chord.frets)
                if fret == 0
            ]
            muted_strings = [
                string_name
                for string_name, fret in zip(STRING_ORDER, selected_chord.frets)
                if fret is None
            ]

            def describe_strings(string_names: list[str]) -> str:
                if not string_names:
                    return "Nenhuma"
                return ", ".join(
                    f"{string_name} ({6 - STRING_ORDER.index(string_name)}ª)"
                    for string_name in string_names
                )

            strum_number = 6 - STRING_ORDER.index(selected_chord.strum_from)
            st.markdown(f"**Cordas soltas (O):** {describe_strings(open_strings)}")
            st.markdown(f"**Cordas abafadas (X):** {describe_strings(muted_strings)}")
            st.markdown(
                f"**Toque a partir da:** {strum_number}ª corda "
                f"({selected_chord.strum_from})."
            )
            st.info(selected_chord.beginner_tip)

    render_chord_challenge(chords, selected_chord)

st.markdown("</section>", unsafe_allow_html=True)

st.markdown('<section id="progresso" class="progress-section">', unsafe_allow_html=True)
progress_col1, progress_col2 = st.columns([1.25, 2], gap="medium")

with progress_col1:
    st.markdown(
        """
        <article class="progress-card">
            <div class="progress-card-header">
                <span>Seu progresso</span>
                <span class="progress-badge">0%</span>
            </div>
            <div class="progress-track"><div class="progress-fill"></div></div>
            <strong class="progress-value">0</strong>
            <span class="progress-label">acordes aprendidos</span>
        </article>
        """,
        unsafe_allow_html=True,
    )

with progress_col2:
    st.markdown(
        """
        <article class="welcome-card">
            <span class="welcome-kicker">PRIMEIRO PASSO</span>
            <h2>Pronto para comecar?</h2>
            <p>A base do projeto esta preparada. As aulas e os recursos interativos serao implementados nas proximas etapas.</p>
        </article>
        """,
        unsafe_allow_html=True,
    )

st.markdown("</section>", unsafe_allow_html=True)
st.markdown("</main>", unsafe_allow_html=True)
