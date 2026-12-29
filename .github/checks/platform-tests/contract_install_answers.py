# Contract tests of the measure for the answers of an app that installs .NET.
import unittest

from desktop.install_answers import longest_part


# The part of the longest answer.
class LongestPartTests(unittest.TestCase):
    # Answers that follow each other quickly take a small part, and those before the start and after the end none.
    def test_quick_answers_take_a_small_part(self) -> None:
        answers = [(0, 9), (9, 11), (11, 13), (13, 15), (15, 17), (17, 19), (19, 21), (21, 99)]
        self.assertEqual(0.2, longest_part(answers, 10, 20))

    # A fault: the app gives no answer until it is done.
    def test_an_answer_that_waits_for_the_end_takes_nearly_all(self) -> None:
        self.assertEqual(0.9, longest_part([(9, 11), (11, 22)], 10, 20))
