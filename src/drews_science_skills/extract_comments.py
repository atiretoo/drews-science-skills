"""Extract collaborator comments and tracked changes from DOCX, PPTX, and PDF files.

Outputs a unified triage table in CSV, JSON, or Markdown so `.qmd` remains the
single canonical authoring source.

Exit codes: 0 on success, 2 on usage/missing/corrupt/unsupported input.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple
import xml.etree.ElementTree as ET

from pypdf import PdfReader

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W14_NS = "http://schemas.microsoft.com/office/word/2010/wordml"
W15_NS = "http://schemas.microsoft.com/office/word/2012/wordml"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"

SUPPORTED_EXTENSIONS = {".docx", ".pptx", ".pdf"}
CSV_FIELDS: Tuple[str, ...] = (
    "comment_id",
    "source_file",
    "format",
    "kind",
    "location",
    "author",
    "date",
    "anchor_text",
    "text",
    "status",
    "parent_id",
    "disposition",
)
PDF_SKIP_SUBTYPES = {"/Link", "/Widget"}
PDF_REVIEW_SUBTYPES = {
    "/Text",
    "/FreeText",
    "/Highlight",
    "/Underline",
    "/StrikeOut",
    "/Squiggly",
    "/Caret",
}


class ExtractCommentsError(Exception):
    """Usage, I/O, format, or corrupt-document error (exit code 2)."""


@dataclass
class CommentRecord:
    """Normalized collaborator comment, tracked change, or PDF annotation."""

    comment_id: str
    source_file: str
    format: str
    kind: str
    location: str
    author: str
    date: str
    anchor_text: str
    text: str
    status: str
    parent_id: str
    disposition: str = ""


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _attr_by_local(elem: ET.Element, name: str, default: str = "") -> str:
    if name in elem.attrib:
        return elem.attrib[name]
    suffix = f"}}{name}"
    for k, v in elem.attrib.items():
        if k.endswith(suffix):
            return v
    return default


def _clean_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _read_xml_from_zip(zf: zipfile.ZipFile, member: str) -> Optional[ET.Element]:
    if member not in zf.namelist():
        return None
    try:
        return ET.fromstring(zf.read(member))
    except ET.ParseError as exc:
        raise ExtractCommentsError(f"malformed XML in {member}: {exc}") from exc


def _docx_paragraph_text(p_elem: ET.Element, include_del: bool = False) -> str:
    parts: List[str] = []
    for elem in p_elem.iter():
        lname = _local(elem.tag)
        if lname == "t" and elem.text:
            parts.append(elem.text)
        elif include_del and lname == "delText" and elem.text:
            parts.append(elem.text)
    return _clean_ws("".join(parts))


def _docx_heading_label(p_elem: ET.Element) -> Optional[str]:
    p_pr = p_elem.find(f"{{{W_NS}}}pPr")
    if p_pr is None:
        return None
    p_style = p_pr.find(f"{{{W_NS}}}pStyle")
    if p_style is None:
        return None
    val = _attr_by_local(p_style, "val")
    if re.match(r"^Heading\d*$", val, re.IGNORECASE):
        text = _docx_paragraph_text(p_elem)
        return text or val
    return None


def _docx_comments_extended(zf: zipfile.ZipFile) -> Dict[str, Tuple[str, str]]:
    """Map word/comments.xml paraId -> (status, parent_para_id)."""
    root = _read_xml_from_zip(zf, "word/commentsExtended.xml")
    if root is None:
        return {}
    ext: Dict[str, Tuple[str, str]] = {}
    for elem in root.iter():
        if _local(elem.tag) != "commentEx":
            continue
        para_id = _attr_by_local(elem, "paraId")
        if not para_id:
            continue
        done_raw = _attr_by_local(elem, "done", "0").lower()
        status = "resolved" if done_raw in ("1", "true") else "open"
        parent_para = _attr_by_local(elem, "paraIdParent")
        ext[para_id] = (status, parent_para)
    return ext


def _docx_walk_document(
    doc_root: Optional[ET.Element], source_name: str
) -> Tuple[Dict[str, str], Dict[str, str], List[CommentRecord]]:
    """Return (anchor_by_comment_id, location_by_comment_id, tracked_changes)."""
    anchors: Dict[str, List[str]] = {}
    locations: Dict[str, str] = {}
    tracked: List[CommentRecord] = []
    if doc_root is None:
        return {}, {}, []

    active_ids: List[str] = []
    current_heading: Optional[str] = None
    body = doc_root.find(f"{{{W_NS}}}body")
    paragraphs = list(body.findall(f".//{{{W_NS}}}p")) if body is not None else list(doc_root.iter(f"{{{W_NS}}}p"))

    for idx, p_elem in enumerate(paragraphs, start=1):
        heading = _docx_heading_label(p_elem)
        if heading:
            current_heading = heading
        loc = f"Heading: {current_heading}" if current_heading else f"Paragraph {idx}"
        para_text = _docx_paragraph_text(p_elem, include_del=True)

        for elem in p_elem.iter():
            lname = _local(elem.tag)
            if lname == "commentRangeStart":
                cid = _attr_by_local(elem, "id")
                if cid:
                    if cid not in active_ids:
                        active_ids.append(cid)
                    locations.setdefault(cid, loc)
            elif lname == "commentRangeEnd":
                cid = _attr_by_local(elem, "id")
                if cid in active_ids:
                    active_ids.remove(cid)
            elif lname == "t" and elem.text and active_ids:
                for cid in active_ids:
                    anchors.setdefault(cid, []).append(elem.text)

        for elem in p_elem.iter():
            lname = _local(elem.tag)
            if lname not in ("ins", "del"):
                continue
            tag_name = "t" if lname == "ins" else "delText"
            change_text = _clean_ws("".join(t.text for t in elem.iter(f"{{{W_NS}}}{tag_name}") if t.text))
            if not change_text:
                continue
            rev_id = _attr_by_local(elem, "id") or f"rev-{idx}-{len(tracked) + 1}"
            kind = "insertion" if lname == "ins" else "deletion"
            tracked.append(
                CommentRecord(
                    comment_id=f"{kind}:{rev_id}",
                    source_file=source_name,
                    format="docx",
                    kind=kind,
                    location=loc,
                    author=_attr_by_local(elem, "author"),
                    date=_attr_by_local(elem, "date"),
                    anchor_text=para_text,
                    text=change_text,
                    status="open",
                    parent_id="",
                )
            )

    anchor_map = {cid: _clean_ws("".join(chunks)) for cid, chunks in anchors.items()}
    return anchor_map, locations, tracked


def extract_docx_comments(path: Path) -> List[CommentRecord]:
    """Extract comments and tracked changes from a `.docx` archive."""
    source_name = path.name
    try:
        zf = zipfile.ZipFile(path, "r")
    except (zipfile.BadZipFile, OSError) as exc:
        raise ExtractCommentsError(f"cannot open docx archive {path}: {exc}") from exc

    with zf:
        comments_root = _read_xml_from_zip(zf, "word/comments.xml")
        doc_root = _read_xml_from_zip(zf, "word/document.xml")
        ext_map = _docx_comments_extended(zf)

    anchors, locations, tracked = _docx_walk_document(doc_root, source_name)
    records: List[CommentRecord] = []

    if comments_root is not None:
        para_to_cid: Dict[str, str] = {}
        raw_rows: List[Tuple[str, str, str, str, str]] = []
        for elem in comments_root.findall(f".//{{{W_NS}}}comment"):
            cid = _attr_by_local(elem, "id")
            author = _attr_by_local(elem, "author")
            date = _attr_by_local(elem, "date")
            text = _clean_ws(" ".join(_docx_paragraph_text(p) for p in elem.findall(f".//{{{W_NS}}}p")))
            if not text:
                text = _clean_ws("".join(t.text for t in elem.iter(f"{{{W_NS}}}t") if t.text))
            para_id = ""
            for p_elem in elem.findall(f".//{{{W_NS}}}p"):
                pid = _attr_by_local(p_elem, "paraId")
                if pid:
                    para_id = pid
                    para_to_cid[pid] = cid
                    break
            raw_rows.append((cid, author, date, text, para_id))

        for cid, author, date, text, para_id in raw_rows:
            status, parent_para = ext_map.get(para_id, ("open", ""))
            parent_id = para_to_cid.get(parent_para, parent_para) if parent_para else ""
            records.append(
                CommentRecord(
                    comment_id=cid,
                    source_file=source_name,
                    format="docx",
                    kind="comment",
                    location=locations.get(cid, "Document"),
                    author=author,
                    date=date,
                    anchor_text=anchors.get(cid, ""),
                    text=text,
                    status=status,
                    parent_id=parent_id,
                )
            )

    records.extend(tracked)
    return records


def _pptx_slide_number(member: str) -> int:
    match = re.search(r"slide(\d+)\.xml$", member)
    return int(match.group(1)) if match else 0


def _pptx_slide_title(slide_root: ET.Element) -> str:
    for sp in slide_root.iter(f"{{{P_NS}}}sp"):
        ph = sp.find(f".//{{{P_NS}}}ph")
        if ph is not None and _attr_by_local(ph, "type") in ("title", "ctrTitle"):
            title = _clean_ws("".join(t.text for t in sp.iter(f"{{{A_NS}}}t") if t.text))
            if title:
                return title
    return ""


def _pptx_authors(zf: zipfile.ZipFile) -> Tuple[Dict[str, str], Dict[str, str]]:
    legacy: Dict[str, str] = {}
    legacy_root = _read_xml_from_zip(zf, "ppt/commentAuthors.xml")
    if legacy_root is not None:
        for elem in legacy_root.iter():
            if _local(elem.tag) == "cmAuthor":
                aid = _attr_by_local(elem, "id")
                if aid:
                    legacy[aid] = _attr_by_local(elem, "name")

    modern: Dict[str, str] = {}
    modern_root = _read_xml_from_zip(zf, "ppt/authors.xml")
    if modern_root is not None:
        for elem in modern_root.iter():
            if _local(elem.tag) == "author":
                aid = _attr_by_local(elem, "id")
                if aid:
                    modern[aid] = _attr_by_local(elem, "name")
    return legacy, modern


def _pptx_comment_locations(zf: zipfile.ZipFile) -> Dict[str, str]:
    """Map `ppt/comments/<file>.xml` -> `Slide N[: title]` via slide `.rels`."""
    locations: Dict[str, str] = {}
    slides = sorted(
        (m for m in zf.namelist() if re.match(r"^ppt/slides/slide\d+\.xml$", m)),
        key=_pptx_slide_number,
    )
    for slide_path in slides:
        num = _pptx_slide_number(slide_path)
        slide_root = _read_xml_from_zip(zf, slide_path)
        title = _pptx_slide_title(slide_root) if slide_root is not None else ""
        label = f"Slide {num}: {title}" if title else f"Slide {num}"
        rels_path = f"ppt/slides/_rels/slide{num}.xml.rels"
        rels_root = _read_xml_from_zip(zf, rels_path)
        if rels_root is None:
            continue
        for rel in rels_root:
            if _local(rel.tag) != "Relationship":
                continue
            target = _attr_by_local(rel, "Target")
            if "comments/" not in target:
                continue
            normalized = target.lstrip("/")
            if normalized.startswith("../"):
                normalized = "ppt/" + normalized[3:]
            elif not normalized.startswith("ppt/"):
                normalized = "ppt/slides/" + normalized
            locations[normalized] = label
    return locations


def extract_pptx_comments(path: Path) -> List[CommentRecord]:
    """Extract legacy and modern comments from a `.pptx` archive."""
    source_name = path.name
    try:
        zf = zipfile.ZipFile(path, "r")
    except (zipfile.BadZipFile, OSError) as exc:
        raise ExtractCommentsError(f"cannot open pptx archive {path}: {exc}") from exc

    records: List[CommentRecord] = []
    with zf:
        legacy_authors, modern_authors = _pptx_authors(zf)
        loc_map = _pptx_comment_locations(zf)
        comment_files = sorted(
            m for m in zf.namelist() if m.startswith("ppt/comments/") and m.endswith(".xml")
        )
        for member in comment_files:
            root = _read_xml_from_zip(zf, member)
            if root is None:
                continue
            location = loc_map.get(member, "Presentation")
            is_modern = "modernComment" in member or "2018/main" in root.tag
            for idx, elem in enumerate(root.iter(), start=1):
                if _local(elem.tag) != "cm":
                    continue
                author_id = _attr_by_local(elem, "authorId")
                if is_modern:
                    cid = _attr_by_local(elem, "id") or f"{Path(member).stem}-{idx}"
                    author = modern_authors.get(author_id, author_id)
                    date = _attr_by_local(elem, "created") or _attr_by_local(elem, "dt")
                    status_raw = _attr_by_local(elem, "status", "active").lower()
                    status = "resolved" if status_raw in ("closed", "resolved", "done") else "open"
                    parent_id = _attr_by_local(elem, "parentId")
                    text_parts = [t.text for t in elem.iter() if _local(t.tag) == "t" and t.text]
                    text = _clean_ws(" ".join(text_parts))
                else:
                    cid = _attr_by_local(elem, "idx") or f"{Path(member).stem}-{idx}"
                    author = legacy_authors.get(author_id, author_id)
                    date = _attr_by_local(elem, "dt")
                    status = "open"
                    parent_id = ""
                    text_parts = [t.text for t in elem.iter() if _local(t.tag) == "text" and t.text]
                    text = _clean_ws(" ".join(text_parts))
                if not text:
                    continue
                records.append(
                    CommentRecord(
                        comment_id=cid,
                        source_file=source_name,
                        format="pptx",
                        kind="comment",
                        location=location,
                        author=author,
                        date=date,
                        anchor_text="",
                        text=text,
                        status=status,
                        parent_id=parent_id,
                    )
                )
    return records


def _pdf_annot_id(annot_ref: object, page_num: int, index: int) -> str:
    idnum = getattr(annot_ref, "idnum", None)
    return f"pdf-obj-{idnum}" if idnum is not None else f"pdf-p{page_num}-{index}"


def extract_pdf_comments(path: Path) -> List[CommentRecord]:
    """Extract review annotations from a `.pdf` file via `pypdf`."""
    source_name = path.name
    try:
        reader = PdfReader(str(path))
    except Exception as exc:
        raise ExtractCommentsError(f"cannot read pdf {path}: {exc}") from exc

    records: List[CommentRecord] = []
    for page_num, page in enumerate(reader.pages, start=1):
        annots = page.get("/Annots")
        if not annots:
            continue
        for idx, annot_ref in enumerate(annots, start=1):
            annot = annot_ref.get_object()
            subtype = str(annot.get("/Subtype", ""))
            if subtype in PDF_SKIP_SUBTYPES:
                continue
            contents = _clean_ws(str(annot.get("/Contents", "") or ""))
            if subtype not in PDF_REVIEW_SUBTYPES and not contents:
                continue
            if not contents:
                continue
            irt = annot.raw_get("/IRT") if ("/IRT" in annot and hasattr(annot, "raw_get")) else annot.get("/IRT")
            parent_id = ""
            if irt is not None and getattr(irt, "idnum", None) is not None:
                parent_id = f"pdf-obj-{irt.idnum}"
            records.append(
                CommentRecord(
                    comment_id=_pdf_annot_id(annot_ref, page_num, idx),
                    source_file=source_name,
                    format="pdf",
                    kind="annotation",
                    location=f"Page {page_num}",
                    author=str(annot.get("/T", "") or ""),
                    date=str(annot.get("/M") or annot.get("/CreationDate") or ""),
                    anchor_text="",
                    text=contents,
                    status="open",
                    parent_id=parent_id,
                )
            )
    return records


def extract_comments_from_file(path: Path) -> List[CommentRecord]:
    """Dispatch a single `.docx`, `.pptx`, or `.pdf` file to its extractor."""
    if not path.is_file():
        raise ExtractCommentsError(f"input file not found: {path}")
    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ExtractCommentsError(
            f"unsupported file extension {ext!r} for {path} (expected .docx, .pptx, or .pdf)"
        )
    if ext == ".docx":
        return extract_docx_comments(path)
    if ext == ".pptx":
        return extract_pptx_comments(path)
    return extract_pdf_comments(path)


def format_csv(records: Iterable[CommentRecord]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(CSV_FIELDS), lineterminator="\n")
    writer.writeheader()
    for rec in records:
        writer.writerow(asdict(rec))
    return buf.getvalue()


def format_json(records: Sequence[CommentRecord]) -> str:
    return json.dumps([asdict(rec) for rec in records], indent=2, ensure_ascii=False) + "\n"


def format_markdown(records: Sequence[CommentRecord]) -> str:
    if not records:
        return "# Extracted Comments\n\n_No comments, tracked changes, or annotations found._\n"
    lines = [
        "# Extracted Comments",
        "",
        "| ID | Source | Format | Kind | Location | Author | Date | Status | Anchor | Comment | Disposition |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for rec in records:
        cells = [
            rec.comment_id,
            rec.source_file,
            rec.format,
            rec.kind,
            rec.location,
            rec.author,
            rec.date,
            rec.status,
            rec.anchor_text,
            rec.text,
            rec.disposition,
        ]
        escaped = [c.replace("|", "\\|").replace("\n", " ") for c in cells]
        lines.append("| " + " | ".join(escaped) + " |")
    return "\n".join(lines) + "\n"


def _resolve_output_format(fmt: Optional[str], out_path: Optional[Path]) -> str:
    if fmt is not None:
        return fmt
    if out_path is not None:
        ext = out_path.suffix.lower()
        if ext == ".json":
            return "json"
        if ext in (".md", ".markdown"):
            return "markdown"
    return "csv"


def cmd_extract_comments(args: argparse.Namespace) -> int:
    records: List[CommentRecord] = []
    for path in args.inputs:
        records.extend(extract_comments_from_file(path))
    if args.exclude_resolved:
        records = [rec for rec in records if rec.status != "resolved"]

    fmt = _resolve_output_format(args.format, args.out)
    if fmt == "json":
        rendered = format_json(records)
    elif fmt == "markdown":
        rendered = format_markdown(records)
    else:
        rendered = format_csv(records)

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8", newline="")
    else:
        sys.stdout.write(rendered)

    print(
        f"PASS extract-comments: {len(records)} item(s) extracted from {len(args.inputs)} file(s)",
        file=sys.stderr,
    )
    return 0


def build_parser(prog: Optional[str] = None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog or "dss extract-comments",
        description="Extract collaborator comments, tracked changes, and annotations from .docx, .pptx, and .pdf files.",
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="one or more .docx, .pptx, or .pdf files",
    )
    parser.add_argument(
        "--format",
        choices=("csv", "json", "markdown"),
        help="output format (default: inferred from --out extension, else csv)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        help="optional output file path (default: stdout)",
    )
    parser.add_argument(
        "--exclude-resolved",
        action="store_true",
        help="omit comments marked resolved/closed",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None, prog: Optional[str] = None) -> int:
    args = build_parser(prog=prog).parse_args(argv)
    try:
        return cmd_extract_comments(args)
    except ExtractCommentsError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
