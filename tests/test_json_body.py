import unittest

from src.validation import ValidationError, parse_json_body


class JsonBodyTests(unittest.TestCase):
    def test_reject_nonfinite_numbers_even_in_nested_fields(self):
        for token in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(token=token), self.assertRaises(ValidationError) as error:
                parse_json_body('{"title":"Buy milk","extra":[' + token + ']}')
            self.assertEqual(error.exception.code, "INVALID_JSON")

    def test_allow_literal_text_and_finite_numbers(self):
        self.assertEqual(
            parse_json_body('{"title":"NaN","extra":-1.25e2}'),
            {"title": "NaN", "extra": -125},
        )
