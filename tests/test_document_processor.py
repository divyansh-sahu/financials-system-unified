from pathlib import Path
import unittest

import fitz

from sources.uk.document_processor.scanner import DocumentScanner


ROOT = Path(__file__).resolve().parents[1]
DYSON_PDF = ROOT / "tests/filings/ch/02627406_MzQ4MzU0MTMzMWFkaXF6a2N4.pdf"


class DocumentScannerTest(unittest.TestCase):
    def test_scans_a_requested_page_range(self) -> None:
        index = DocumentScanner().scan_pdf(DYSON_PDF.read_bytes(), page_start=28, page_end=29)

        self.assertEqual(index.document_page_count, 48)
        self.assertEqual(index.page_count, 2)
        self.assertEqual([page.page_number for page in index.pages], [28, 29])

    def test_scanned_dyson_statement_pages_are_read_by_ocr(self) -> None:
        scanner = DocumentScanner()
        document = fitz.open(DYSON_PDF)
        try:
            income_text, income_confidence, *_ = scanner._ocr_page(document[27], include_words=True)
            balance_text, balance_confidence, *_ = scanner._ocr_page(document[28], include_words=True)
        finally:
            document.close()

        self.assertGreater(income_confidence or 0, 50)
        self.assertGreater(balance_confidence or 0, 50)
        self.assertIn("turnover", income_text.lower())
        self.assertIn("total equity", balance_text.lower())


if __name__ == "__main__":
    unittest.main()
