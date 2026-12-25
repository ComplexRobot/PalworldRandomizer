# The cases of the text in which a Mac hands over a result.
import unittest

from mark import Mark
from result import MOST_CHARACTERS, read_result, write_result


# What the coordinator reads from the text.
class ResultCases(unittest.TestCase):
    # The text loses its line breaks and is cut to MOST_CHARACTERS.
    def test_a_result_is_read_as_one_short_line(self) -> None:
        text = write_result(Mark.FAILED, "a\n::error::b" + "c" * 500, True)
        status, is_last = read_result(text, "https://log")
        self.assertEqual(("failure", Mark.FAILED, "https://log", True), (status.state, status.mark, status.address,
            is_last))
        self.assertTrue(status.description.startswith("a::error::b"))
        self.assertEqual(MOST_CHARACTERS, len(status.description))

    # Text in any other form counts as a lost result.
    def test_any_other_text_is_no_result(self) -> None:
        for text in ("", "[]", "{}", '"passed"', '{"mark": "testing", "description": ""}', '{"mark": ["passed"]}',
            "{" * 5000):
            self.assertIs(Mark.LOST, read_result(text, "")[0].mark)


if __name__ == "__main__":
    unittest.main()