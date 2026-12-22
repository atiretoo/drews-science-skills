"""Tests for `dss extract-comments` across DOCX, PPTX, and PDF fixtures."""

from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject


def _run_dss(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "drews_science_skills.cli", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _make_docx(path: Path) -> Path:
    document_xml = """<?xml version="1.0" encoding="UTF-8"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p>
      <w:pPr><w:pStyle w:val="Heading1"/></w:pPr>
      <w:r><w:t>Methods</w:t></w:r>
    </w:p>
    <w:p>
      <w:r><w:t>Baseline </w:t></w:r>
      <w:commentRangeStart w:id="1"/>
      <w:r><w:t>clearance rate</w:t></w:r>
      <w:commentRangeEnd w:id="1"/>
      <w:r><w:t> was fixed.</w:t></w:r>
      <w:ins w:id="10" w:author="Alice" w:date="2026-12-01T10:00:00Z">
        <w:r><w:t>Added sensitivity check.</w:t></w:r>
      </w:ins>
      <w:del w:id="11" w:author="Bob" w:date="2026-12-01T11:00:00Z">
        <w:r><w:delText>Old claim.</w:delText></w:r>
      </w:del>
    </w:p>
    <w:p>
      <w:commentRangeStart w:id="2"/>
      <w:r><w:t>Resolved target</w:t></w:r>
      <w:commentRangeEnd w:id="2"/>
    </w:p>
  </w:body>
</w:document>"""
    comments_xml = """<?xml version="1.0" encoding="UTF-8"?>
<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml">
  <w:comment w:id="1" w:author="Dr. Reviewer" w:date="2026-12-01T09:00:00Z">
    <w:p w14:paraId="AAAA0001"><w:r><w:t>Please cite source table.</w:t></w:r></w:p>
  </w:comment>
  <w:comment w:id="2" w:author="Coauthor" w:date="2026-12-01T09:30:00Z">
    <w:p w14:paraId="AAAA0002"><w:r><w:t>Already fixed.</w:t></w:r></w:p>
  </w:comment>
</w:comments>"""
    comments_ext_xml = """<?xml version="1.0" encoding="UTF-8"?>
<w15:commentsEx xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml">
  <w15:commentEx w15:paraId="AAAA0001" w15:done="0"/>
  <w15:commentEx w15:paraId="AAAA0002" w15:done="1" w15:paraIdParent="AAAA0001"/>
</w15:commentsEx>"""
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("word/document.xml", document_xml)
        zf.writestr("word/comments.xml", comments_xml)
        zf.writestr("word/commentsExtended.xml", comments_ext_xml)
    return path


def _make_pptx(path: Path) -> Path:
    slide1 = """<?xml version="1.0" encoding="UTF-8"?>
<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
       xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <p:cSld><p:spTree><p:sp>
    <p:nvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>
    <p:txBody><a:p><a:r><a:t>Model Overview</a:t></a:r></a:p></p:txBody>
  </p:sp></p:spTree></p:cSld>
</p:sld>"""
    slide2 = """<?xml version="1.0" encoding="UTF-8"?>
<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
       xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <p:cSld><p:spTree/></p:cSld>
</p:sld>"""
    rels1 = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments" Target="../comments/comment1.xml"/>
</Relationships>"""
    rels2 = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.microsoft.com/office/2018/10/relationships/comments" Target="../comments/modernComment_1.xml"/>
</Relationships>"""
    legacy_authors = """<?xml version="1.0" encoding="UTF-8"?>
<p:cmAuthorLst xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cmAuthor id="0" name="Legacy Reviewer"/>
</p:cmAuthorLst>"""
    legacy_comments = """<?xml version="1.0" encoding="UTF-8"?>
<p:cmLst xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cm authorId="0" dt="2026-12-02T08:00:00Z" idx="1">
    <p:text>Clarify axis units.</p:text>
  </p:cm>
</p:cmLst>"""
    modern_authors = """<?xml version="1.0" encoding="UTF-8"?>
<p188:authorLst xmlns:p188="http://schemas.microsoft.com/office/powerpoint/2018/8/main">
  <p188:author id="{AUTH-1}" name="Modern Coauthor"/>
</p188:authorLst>"""
    modern_comments = """<?xml version="1.0" encoding="UTF-8"?>
<p188:cmLst xmlns:p188="http://schemas.microsoft.com/office/powerpoint/2018/8/main"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <p188:cm id="{CM-1}" authorId="{AUTH-1}" created="2026-12-02T09:00:00Z" status="closed">
    <p188:txBody><a:p><a:r><a:t>Done on v2 deck.</a:t></a:r></a:p></p188:txBody>
  </p188:cm>
</p188:cmLst>"""
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("ppt/slides/slide1.xml", slide1)
        zf.writestr("ppt/slides/slide2.xml", slide2)
        zf.writestr("ppt/slides/_rels/slide1.xml.rels", rels1)
        zf.writestr("ppt/slides/_rels/slide2.xml.rels", rels2)
        zf.writestr("ppt/commentAuthors.xml", legacy_authors)
        zf.writestr("ppt/comments/comment1.xml", legacy_comments)
        zf.writestr("ppt/authors.xml", modern_authors)
        zf.writestr("ppt/comments/modernComment_1.xml", modern_comments)
    return path


def _make_pdf(path: Path) -> Path:
    writer = PdfWriter()
    page = writer.add_blank_page(width=400, height=400)
    sticky = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Text"),
            NameObject("/T"): TextStringObject("PDF Reviewer"),
            NameObject("/M"): TextStringObject("D:20261203120000Z"),
            NameObject("/Contents"): TextStringObject("Check Figure 2 threshold."),
        }
    )
    highlight = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Highlight"),
            NameObject("/T"): TextStringObject("Editor"),
            NameObject("/Contents"): TextStringObject("Tighten phrasing here."),
        }
    )
    link = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Link"),
            NameObject("/Contents"): TextStringObject("Should be skipped."),
        }
    )
    page[NameObject("/Annots")] = ArrayObject(
        [
            writer._add_object(sticky),
            writer._add_object(highlight),
            writer._add_object(link),
        ]
    )
    with path.open("wb") as handle:
        writer.write(handle)
    return path


def test_extract_comments_docx_pptx_pdf_csv_json_markdown(tmp_path: Path):
    docx = _make_docx(tmp_path / "draft.docx")
    pptx = _make_pptx(tmp_path / "slides.pptx")
    pdf = _make_pdf(tmp_path / "proof.pdf")

    proc_csv = _run_dss("extract-comments", str(docx), str(pptx), str(pdf))
    assert proc_csv.returncode == 0, proc_csv.stderr
    assert "8 item(s) extracted from 3 file(s)" in proc_csv.stderr
    rows = list(csv.DictReader(io.StringIO(proc_csv.stdout)))
    assert len(rows) == 8

    by_text = {r["text"]: r for r in rows}
    assert by_text["Please cite source table."]["location"] == "Heading: Methods"
    assert by_text["Please cite source table."]["anchor_text"] == "clearance rate"
    assert by_text["Please cite source table."]["status"] == "open"
    assert by_text["Already fixed."]["status"] == "resolved"
    assert by_text["Already fixed."]["parent_id"] == "1"
    assert by_text["Added sensitivity check."]["kind"] == "insertion"
    assert by_text["Old claim."]["kind"] == "deletion"
    assert by_text["Clarify axis units."]["location"] == "Slide 1: Model Overview"
    assert by_text["Clarify axis units."]["author"] == "Legacy Reviewer"
    assert by_text["Done on v2 deck."]["location"] == "Slide 2"
    assert by_text["Done on v2 deck."]["status"] == "resolved"
    assert by_text["Check Figure 2 threshold."]["location"] == "Page 1"
    assert by_text["Tighten phrasing here."]["author"] == "Editor"
    assert "Should be skipped." not in by_text

    # --exclude-resolved + --out JSON inferred from extension
    json_out = tmp_path / "triage.json"
    proc_json = _run_dss(
        "extract-comments",
        str(docx),
        str(pptx),
        str(pdf),
        "--exclude-resolved",
        "--out",
        str(json_out),
    )
    assert proc_json.returncode == 0, proc_json.stderr
    payload = json.loads(json_out.read_text(encoding="utf-8"))
    assert len(payload) == 6
    assert all(item["status"] != "resolved" for item in payload)

    # Markdown output inferred from .md
    md_out = tmp_path / "triage.md"
    proc_md = _run_dss("extract-comments", str(pdf), "--out", str(md_out))
    assert proc_md.returncode == 0, proc_md.stderr
    md_text = md_out.read_text(encoding="utf-8")
    assert "| ID | Source | Format |" in md_text
    assert "Check Figure 2 threshold." in md_text


def test_extract_comments_empty_and_errors(tmp_path: Path):
    empty_docx = tmp_path / "empty.docx"
    with zipfile.ZipFile(empty_docx, "w") as zf:
        zf.writestr(
            "word/document.xml",
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body/></w:document>',
        )
    proc_empty = _run_dss("extract-comments", str(empty_docx))
    assert proc_empty.returncode == 0
    rows = list(csv.DictReader(io.StringIO(proc_empty.stdout)))
    assert rows == []

    bad_ext = tmp_path / "notes.txt"
    bad_ext.write_text("hi", encoding="utf-8")
    proc_bad = _run_dss("extract-comments", str(bad_ext))
    assert proc_bad.returncode == 2
