from html import escape

from core.chords import Chord, STRING_ORDER


def render_chord_diagram(chord: Chord) -> str:
    width = 360
    height = 316
    left = 78
    top = 68
    string_spacing = 44
    fret_spacing = 46
    visible_frets = 4
    right = left + string_spacing * (len(STRING_ORDER) - 1)
    bottom = top + fret_spacing * visible_frets

    lines: list[str] = [
        (
            f'<svg class="chord-diagram" viewBox="0 0 {width} {height}" '
            f'role="img" aria-label="Diagrama do acorde '
            f'{escape(chord.symbol, quote=True)} — {escape(chord.name, quote=True)}">'
        ),
        (
            f"<title>Diagrama do acorde {escape(chord.symbol)} — "
            f"{escape(chord.name)}</title>"
        ),
    ]

    for string_index, string_name in enumerate(STRING_ORDER):
        x = left + string_index * string_spacing
        lines.append(
            f'<line class="guitar-string" data-kind="string" '
            f'data-string="{escape(string_name, quote=True)}" '
            f'x1="{x}" y1="{top}" x2="{x}" y2="{bottom}" />'
        )

    for fret_line in range(visible_frets + 1):
        y = top + fret_line * fret_spacing
        thickness = 4 if fret_line == 0 else 1.5
        lines.append(
            f'<line class="fret-line" data-kind="fret" '
            f'data-fret-index="{fret_line}" x1="{left}" y1="{y}" '
            f'x2="{right}" y2="{y}" stroke-width="{thickness}" />'
        )
        if fret_line < visible_frets:
            fret_number_y = y + fret_spacing / 2 + 5
            lines.append(
                f'<text class="fret-label" x="48" y="{fret_number_y}">'
                f"{fret_line + 1}</text>"
            )

    for string_index, string_name in enumerate(STRING_ORDER):
        x = left + string_index * string_spacing
        fret = chord.frets[string_index]
        if fret is None:
            lines.append(
                f'<text class="string-state muted" data-state="muted" '
                f'x="{x}" y="42">X</text>'
            )
        elif fret == 0:
            lines.append(
                f'<circle class="string-state open" data-state="open" '
                f'cx="{x}" cy="36" r="6" />'
            )
        else:
            marker_y = top + (fret - 0.5) * fret_spacing
            finger = chord.fingers[string_index]
            lines.append(
                f'<circle class="finger-dot" data-finger="{finger}" '
                f'cx="{x}" cy="{marker_y}" r="13" />'
            )
            lines.append(
                f'<text class="finger-number" data-finger="{finger}" '
                f'x="{x}" y="{marker_y + 5}">{finger}</text>'
            )

        lines.append(
            f'<text class="string-label" x="{x}" y="{bottom + 27}">'
            f"{escape(string_name)}</text>"
        )

    lines.append("</svg>")
    return "\n".join(lines)
