import logging

from peersight import ocr, utils


def test_looks_scanned_detects_empty_and_sparse_pages():
    assert utils.looks_scanned(["", "", ""]) is True
    assert utils.looks_scanned(["  ", None]) is True
    assert utils.looks_scanned(["x" * 500, "y" * 500]) is False
    assert utils.looks_scanned([]) is False


def test_blank_pdf_without_ocr_is_reported_not_silently_empty(
    tmp_path, monkeypatch, caplog
):
    from pypdf import PdfWriter

    path = tmp_path / "scan.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    with open(path, "wb") as handle:
        writer.write(handle)

    monkeypatch.setattr(ocr, "ocr_available", lambda: (False, "Tesseract missing"))
    with caplog.at_level(logging.ERROR):
        assert utils.read_paper_file(str(path)) is None
    assert "appears to be scanned" in caplog.text


def test_ocr_text_is_used_when_available(tmp_path, monkeypatch):
    from pypdf import PdfWriter

    path = tmp_path / "scan.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    with open(path, "wb") as handle:
        writer.write(handle)

    monkeypatch.setattr(ocr, "ocr_pdf", lambda p: "Recognised text from the scan.")
    assert utils.read_paper_file(str(path)) == "Recognised text from the scan."


def test_ocr_available_names_what_is_missing(monkeypatch):
    monkeypatch.setattr("shutil.which", lambda name: None)
    ok, reason = ocr.ocr_available()
    assert ok is False
    assert "Tesseract" in reason
