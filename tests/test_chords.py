import unittest

from components.chord_diagram import render_chord_diagram
from core.chords import load_chords, search_chords


class ChordLibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.chords = load_chords()
        cls.chords_by_symbol = {chord.symbol: chord for chord in cls.chords}

    def test_library_has_requested_chords_in_order(self) -> None:
        self.assertEqual(
            [chord.symbol for chord in self.chords],
            ["A", "D", "E", "C", "G", "Am", "Em"],
        )

    def test_open_chord_fingerings_match_standard_shapes(self) -> None:
        expected = {
            "A": (("X", 0, 2, 2, 2, 0), (None, None, 1, 2, 3, None)),
            "D": (("X", "X", 0, 2, 3, 2), (None, None, None, 1, 3, 2)),
            "E": ((0, 2, 2, 1, 0, 0), (None, 2, 3, 1, None, None)),
            "C": (("X", 3, 2, 0, 1, 0), (None, 3, 2, None, 1, None)),
            "G": ((3, 2, 0, 0, 0, 3), (2, 1, None, None, None, 3)),
            "Am": (("X", 0, 2, 2, 1, 0), (None, None, 2, 3, 1, None)),
            "Em": ((0, 2, 2, 0, 0, 0), (None, 2, 3, None, None, None)),
        }

        for symbol, (expected_frets, expected_fingers) in expected.items():
            with self.subTest(chord=symbol):
                chord = self.chords_by_symbol[symbol]
                actual_frets = tuple("X" if fret is None else fret for fret in chord.frets)
                self.assertEqual(actual_frets, expected_frets)
                self.assertEqual(chord.fingers, expected_fingers)

    def test_search_is_accent_and_case_insensitive(self) -> None:
        self.assertEqual(
            [chord.symbol for chord in search_chords(self.chords, "LÁ MENOR")],
            ["Am"],
        )
        self.assertEqual(
            [chord.symbol for chord in search_chords(self.chords, "em")],
            ["Em"],
        )

    def test_search_returns_all_for_empty_query_and_none_for_unknown(self) -> None:
        self.assertEqual(search_chords(self.chords, ""), self.chords)
        self.assertEqual(search_chords(self.chords, "F#m"), ())

    def test_diagram_shows_six_strings_four_frets_and_markers(self) -> None:
        svg = render_chord_diagram(self.chords_by_symbol["A"])

        self.assertEqual(svg.count('data-kind="string"'), 6)
        self.assertEqual(svg.count('data-kind="fret"'), 5)
        self.assertIn('data-state="muted"', svg)
        self.assertIn('data-state="open"', svg)
        self.assertIn('data-finger="1"', svg)
        self.assertIn('data-finger="2"', svg)
        self.assertIn('data-finger="3"', svg)


if __name__ == "__main__":
    unittest.main()
