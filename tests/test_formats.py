import pytest

from peersight import formats, utils

LATEX = r"""
\documentclass{article}
\title{A Study of Things}
\begin{document}
\begin{abstract}
We study things.
\end{abstract}
% a hidden comment line
\section{Introduction}
Prior work \cite{smith2020} shows \textbf{strong} effects~\ref{fig1}.
\subsection{Scope}
Ratio is 50\% here.
\section{Method}
Done \\ next line.
\end{document}
"""


def test_latex_keeps_headings_and_drops_markup():
    text = formats.latex_to_text(LATEX)
    assert "## A Study of Things" in text
    assert "## Introduction" in text
    assert "### Scope" in text
    assert "[smith2020]" in text
    assert "strong effects" in text
    assert "\\" not in text.replace("\\%", "")  # no leftover commands
    assert "hidden comment" not in text
    assert "50%" in text


def test_latex_file_reads_through_utils(tmp_path):
    path = tmp_path / "paper.tex"
    path.write_text(LATEX, encoding="utf-8")
    content = utils.read_paper_file(str(path))
    assert content is not None and "## Introduction" in content


def test_docx_without_library_gives_clear_error(monkeypatch, tmp_path):
    monkeypatch.setattr(formats, "DOCX_AVAILABLE", False)
    path = tmp_path / "paper.docx"
    path.write_bytes(b"not really docx")
    assert utils.read_paper_file(str(path)) is None


def test_docx_headings_and_paragraphs(tmp_path):
    docx = pytest.importorskip("docx")
    document = docx.Document()
    document.add_heading("Introduction", level=1)
    document.add_paragraph("First paragraph.")
    document.add_heading("Scope", level=2)
    document.add_paragraph("Second paragraph.")
    path = tmp_path / "paper.docx"
    document.save(str(path))
    text = formats.docx_to_text(str(path))
    assert "## Introduction" in text
    assert "### Scope" in text
    assert "First paragraph." in text and "Second paragraph." in text
