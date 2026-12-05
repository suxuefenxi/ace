import unittest

from playbook_utils import extract_json_from_text


class ExtractJsonFromTextTests(unittest.TestCase):
    def test_repairs_unescaped_latex_in_reasoning_and_operation(self):
        response = r'''{
          "reasoning": "Use $(R_p - R_f) / \sigma_p$ and compare with \Delta r.",
          "operations": [{
            "type": "ADD",
            "section": "FORMULAS & CALCULATIONS",
            "content": "Compute with \frac{FV}{e^{rt}} and \times as needed."
          }]
        }'''

        result = extract_json_from_text(response)

        self.assertIsNotNone(result)
        self.assertIn(r"\sigma_p", result["reasoning"])
        self.assertIn(r"\Delta r", result["reasoning"])
        self.assertIn(r"\frac", result["operations"][0]["content"])
        self.assertIn(r"\times", result["operations"][0]["content"])

    def test_repairs_unescaped_latex_when_operations_are_empty(self):
        response = r'''{
          "reasoning": "The existing formula uses V_L = V_U + Debt \times Tax Rate.",
          "operations": []
        }'''

        result = extract_json_from_text(response)

        self.assertEqual(result["operations"], [])
        self.assertIn(r"\times", result["reasoning"])

    def test_preserves_valid_json_escapes(self):
        response = r'''{"reasoning":"Line one\nLine two; formula \\sigma_p","operations":[]}'''

        result = extract_json_from_text(response)

        self.assertEqual(result["reasoning"], "Line one\nLine two; formula \\sigma_p")
        self.assertEqual(result["operations"], [])


if __name__ == "__main__":
    unittest.main()