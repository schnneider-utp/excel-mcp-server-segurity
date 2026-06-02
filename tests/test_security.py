import os
import sys
import tempfile
import unittest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SRC = os.path.join(_REPO_ROOT, "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from excel_mcp.validation import (
    validate_formula,
    validate_formula_for_conditional_format,
    validate_sheet_name,
    DANGEROUS_FUNCTIONS,
)


class TestFormulaValidation(unittest.TestCase):
    def test_safe_formula_allowed(self):
        is_valid, msg = validate_formula("=SUM(A1:A10)")
        self.assertTrue(is_valid)

    def test_unsafe_functions_blocked(self):
        for func in DANGEROUS_FUNCTIONS:
            formula = f"={func}(A1)"
            is_valid, msg = validate_formula(formula)
            self.assertFalse(is_valid, f"{func} should be blocked")
            self.assertIn(func, msg)

    def test_internet_functions_blocked(self):
        for func in ["INDIRECT", "HYPERLINK", "WEBSERVICE"]:
            formula = f"={func}(A1)"
            is_valid, msg = validate_formula(formula)
            self.assertFalse(is_valid)

    def test_info_functions_blocked(self):
        for func in ["INFO", "CELL", "GET.CELL"]:
            formula = f'={func}("filename")'
            is_valid, msg = validate_formula(formula)
            self.assertFalse(is_valid)

    def test_external_execution_blocked(self):
        for func in ["CALL", "EXEC", "EVALUATE"]:
            formula = f"={func}(A1)"
            is_valid, msg = validate_formula(formula)
            self.assertFalse(is_valid)

    def test_missing_equals_rejected(self):
        is_valid, msg = validate_formula("SUM(A1:A10)")
        self.assertFalse(is_valid)
        self.assertIn("must start with '='", msg)

    def test_unbalanced_parens_rejected(self):
        is_valid, msg = validate_formula("=SUM(A1:A10")
        self.assertFalse(is_valid)

    def test_complex_formula_with_dangerous_allowed(self):
        formula = "=IF(A1>0,SUM(A1:A10),0)"
        is_valid, msg = validate_formula(formula)
        self.assertTrue(is_valid)

    def test_complex_formula_with_dangerous_blocked(self):
        formula = "=IF(A1>0,INDIRECT(A1),0)"
        is_valid, msg = validate_formula(formula)
        self.assertFalse(is_valid)


class TestConditionalFormatFormulaValidation(unittest.TestCase):
    def test_safe_formula_allowed(self):
        is_valid, msg = validate_formula_for_conditional_format("=A1>0")
        self.assertTrue(is_valid)

    def test_empty_formula_allowed(self):
        is_valid, msg = validate_formula_for_conditional_format("")
        self.assertTrue(is_valid)

    def test_dangerous_formula_blocked(self):
        is_valid, msg = validate_formula_for_conditional_format("=INDIRECT(A1)")
        self.assertFalse(is_valid)
        self.assertIn("INDIRECT", msg)


class TestSheetNameValidation(unittest.TestCase):
    def test_valid_sheet_names_allowed(self):
        valid_names = ["Sheet1", "Data 2024", "Sales-Report", "Hoja_uno"]
        for name in valid_names:
            is_valid, msg = validate_sheet_name(name)
            self.assertTrue(is_valid, f"{name} should be valid")

    def test_empty_name_rejected(self):
        is_valid, msg = validate_sheet_name("")
        self.assertFalse(is_valid)

    def test_too_long_name_rejected(self):
        long_name = "A" * 32
        is_valid, msg = validate_sheet_name(long_name)
        self.assertFalse(is_valid)
        self.assertIn("exceeds 31", msg)

    def test_control_characters_rejected(self):
        is_valid, msg = validate_sheet_name("Sheet\x001")
        self.assertFalse(is_valid)
        self.assertIn("control characters", msg)

    def test_reserved_windows_names_rejected(self):
        reserved = ["CON", "PRN", "AUX", "NUL", "COM1", "LPT1"]
        for name in reserved:
            is_valid, msg = validate_sheet_name(name)
            self.assertFalse(is_valid, f"{name} should be rejected")
            self.assertIn("reserved", msg.lower())

    def test_invalid_characters_rejected(self):
        invalid = ["/", "\\", "*", "?", ":", "[", "]"]
        for char in invalid:
            is_valid, msg = validate_sheet_name(f"Sheet{char}1")
            self.assertFalse(is_valid, f"Sheet{char}1 should be rejected")

    def test_unicode_name_allowed(self):
        is_valid, msg = validate_sheet_name("Hoja de Datos")
        self.assertTrue(is_valid)


class TestAPIAuthentication(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import mcp

            cls.mcp_available = True
        except ImportError:
            cls.mcp_available = False

    def test_verify_api_key_with_key_set(self):
        if not self.mcp_available:
            self.skipTest("mcp module not installed")

        import excel_mcp.server as server

        old_key = os.environ.get("FASTMCP_API_KEY")
        os.environ["FASTMCP_API_KEY"] = "test_secret_key"
        server.API_KEY = "test_secret_key"

        self.assertTrue(server.verify_api_key({"x-api-key": "test_secret_key"}))
        self.assertFalse(server.verify_api_key({"x-api-key": "wrong_key"}))

        if old_key:
            os.environ["FASTMCP_API_KEY"] = old_key
        else:
            os.environ.pop("FASTMCP_API_KEY", None)

    def test_verify_api_key_without_key_set(self):
        if not self.mcp_available:
            self.skipTest("mcp module not installed")

        import excel_mcp.server as server

        old_key = os.environ.get("FASTMCP_API_KEY")
        os.environ.pop("FASTMCP_API_KEY", None)
        server.API_KEY = None

        self.assertTrue(server.verify_api_key({}))
        self.assertTrue(server.verify_api_key({"authorization": "Bearer anything"}))

        if old_key:
            os.environ["FASTMCP_API_KEY"] = old_key

    def test_verify_origin_with_origins_set(self):
        if not self.mcp_available:
            self.skipTest("mcp module not installed")

        import excel_mcp.server as server

        server.ALLOWED_ORIGINS = ["https://example.com", "https://app.com"]

        self.assertTrue(server.verify_origin("https://example.com"))
        self.assertFalse(server.verify_origin("https://evil.com"))

    def test_verify_origin_without_origins_set(self):
        if not self.mcp_available:
            self.skipTest("mcp module not installed")

        import excel_mcp.server as server

        server.ALLOWED_ORIGINS = []

        self.assertTrue(server.verify_origin("https://anywhere.com"))


if __name__ == "__main__":
    unittest.main()
