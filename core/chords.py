from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import unicodedata


STRING_ORDER = ("E", "A", "D", "G", "B", "e")
FINGER_NAMES = {
    1: "Indicador",
    2: "Médio",
    3: "Anelar",
    4: "Mínimo",
}
CHORD_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "chords.json"


@dataclass(frozen=True)
class Chord:
    symbol: str
    name: str
    aliases: tuple[str, ...]
    frets: tuple[int | None, ...]
    fingers: tuple[int | None, ...]
    strum_from: str
    beginner_tip: str


@dataclass(frozen=True)
class FingerPlacement:
    finger: int
    string: str
    fret: int


def _require_object(value: object, field: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError(f"{field} deve ser um objeto JSON.")

    result: dict[str, object] = {}
    for key, item in value.items():
        if not isinstance(key, str):
            raise ValueError(f"{field} contém uma chave que não é texto.")
        result[key] = item
    return result


def _require_list(value: object, field: str) -> list[object]:
    if not isinstance(value, list):
        raise ValueError(f"{field} deve ser uma lista.")
    return value


def _require_text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} deve ser um texto não vazio.")
    return value.strip()


def _load_chord(raw_chord: object, index: int) -> Chord:
    field = f"chords[{index}]"
    chord_data = _require_object(raw_chord, field)
    symbol = _require_text(chord_data.get("symbol"), f"{field}.symbol")
    name = _require_text(chord_data.get("name"), f"{field}.name")
    strum_from = _require_text(chord_data.get("strum_from"), f"{field}.strum_from")
    beginner_tip = _require_text(chord_data.get("beginner_tip"), f"{field}.beginner_tip")

    aliases = tuple(
        _require_text(alias, f"{field}.aliases[{alias_index}]")
        for alias_index, alias in enumerate(
            _require_list(chord_data.get("aliases"), f"{field}.aliases")
        )
    )
    raw_frets = _require_list(chord_data.get("frets"), f"{field}.frets")
    raw_fingers = _require_list(chord_data.get("fingers"), f"{field}.fingers")
    if len(raw_frets) != len(STRING_ORDER) or len(raw_fingers) != len(STRING_ORDER):
        raise ValueError(f"{field} precisa definir as seis cordas na ordem padrão.")

    frets: list[int | None] = []
    fingers: list[int | None] = []
    for string_index, (raw_fret, raw_finger) in enumerate(zip(raw_frets, raw_fingers)):
        string_name = STRING_ORDER[string_index]
        if raw_fret == "X":
            fret = None
        elif type(raw_fret) is int and raw_fret >= 0:
            fret = raw_fret
        else:
            raise ValueError(
                f"{field}.frets[{string_index}] ({string_name}) deve ser X ou um traste não negativo."
            )

        if raw_finger is None:
            finger = None
        elif type(raw_finger) is int and 1 <= raw_finger <= 4:
            finger = raw_finger
        else:
            raise ValueError(
                f"{field}.fingers[{string_index}] ({string_name}) deve ser null ou um dedo de 1 a 4."
            )

        if fret is None and finger is not None:
            raise ValueError(f"{field}: a corda abafada {string_name} não pode ter dedo.")
        if fret == 0 and finger is not None:
            raise ValueError(f"{field}: a corda solta {string_name} não pode ter dedo.")
        if fret is not None and fret > 0 and finger is None:
            raise ValueError(f"{field}: falta indicar o dedo na corda {string_name}.")

        frets.append(fret)
        fingers.append(finger)

    if strum_from not in STRING_ORDER:
        raise ValueError(f"{field}.strum_from precisa identificar uma das seis cordas.")
    if frets[STRING_ORDER.index(strum_from)] is None:
        raise ValueError(f"{field}.strum_from não pode apontar para uma corda abafada.")

    return Chord(
        symbol=symbol,
        name=name,
        aliases=aliases,
        frets=tuple(frets),
        fingers=tuple(fingers),
        strum_from=strum_from,
        beginner_tip=beginner_tip,
    )


def load_chords(path: Path = CHORD_DATA_PATH) -> tuple[Chord, ...]:
    with path.open(encoding="utf-8") as chord_file:
        raw_data: object = json.load(chord_file)

    data = _require_object(raw_data, "raiz")
    string_order = _require_list(data.get("string_order"), "string_order")
    if tuple(string_order) != STRING_ORDER:
        raise ValueError("string_order deve ser E, A, D, G, B, e (grave para aguda).")

    raw_chords = _require_list(data.get("chords"), "chords")
    chords = tuple(_load_chord(chord, index) for index, chord in enumerate(raw_chords))
    symbols = [chord.symbol.casefold() for chord in chords]
    if len(symbols) != len(set(symbols)):
        raise ValueError("A base contém cifras de acorde duplicadas.")
    return chords


def normalize_search_text(value: str) -> str:
    decomposed = unicodedata.normalize("NFD", value)
    without_accents = "".join(
        character
        for character in decomposed
        if unicodedata.category(character) != "Mn"
    )
    return without_accents.casefold().strip()


def search_chords(chords: tuple[Chord, ...], query: str) -> tuple[Chord, ...]:
    normalized_query = normalize_search_text(query)
    if not normalized_query:
        return chords

    matching: list[Chord] = []
    for chord in chords:
        searchable_names = (chord.symbol, chord.name, *chord.aliases)
        if any(normalized_query in normalize_search_text(name) for name in searchable_names):
            matching.append(chord)
    return tuple(matching)


def finger_placements(chord: Chord) -> tuple[FingerPlacement, ...]:
    placements: list[FingerPlacement] = []
    for finger in range(1, 5):
        for string_index, placed_finger in enumerate(chord.fingers):
            if placed_finger == finger:
                fret = chord.frets[string_index]
                if fret is None or fret == 0:
                    raise ValueError(
                        f"O dedo {finger} está associado a uma corda que não é pressionada."
                    )
                placements.append(
                    FingerPlacement(
                        finger=finger,
                        string=STRING_ORDER[string_index],
                        fret=fret,
                    )
                )
    return tuple(placements)
