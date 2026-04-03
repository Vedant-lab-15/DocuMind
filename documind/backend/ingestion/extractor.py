"""Text extraction from PDF, DOCX, and TXT files with page/section metadata."""
from __future__ import annotations
import io
from dataclasses import dataclass, field
from typing import Optional
import fitz  # PyMuPDF
from docx import Document as DocxDocument


@dataclass
class RawPage:
    page_number: int
    text: str
    section_heading: Optional[str] = None


@dataclass
class RawDocument:
    filename: str
    file_type: str
    pages: list[RawPage] = field(default_factory=list)

    @property
    def page_count(self) -> int:
        return len(self.pages)

    @property
    def full_text(self) -> str:
        return "\n\n".join(p.text for p in self.pages)

    @property
    def first_1000_tokens_text(self) -> str:
        """Approximate first 1000 tokens (~4000 chars) for summarization."""
        return self.full_text[:4000]


def extract(filename: str, content: bytes) -> RawDocument:
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "pdf":
        return _extract_pdf(filename, content)
    elif ext == "docx":
        return _extract_docx(filename, content)
    else:
        return _extract_txt(filename, content)


def _extract_pdf(filename: str, content: bytes) -> RawDocument:
    doc = RawDocument(filename=filename, file_type="pdf")
    pdf = fitz.open(stream=content, filetype="pdf")
    current_heading: Optional[str] = None

    for page_num, page in enumerate(pdf, start=1):
        blocks = page.get_text("dict")["blocks"]
        page_text_parts = []
        page_heading = None

        for block in blocks:
            if block.get("type") != 0:  # text block
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text = span["text"].strip()
                    if not text:
                        continue
                    size = span.get("size", 12)
                    flags = span.get("flags", 0)
                    is_bold = bool(flags & 2**4)
                    # Heuristic: large or bold text = heading
                    if size >= 14 or (is_bold and size >= 12):
                        page_heading = text
                        current_heading = text
                    page_text_parts.append(text)

        page_text = " ".join(page_text_parts)
        doc.pages.append(RawPage(
            page_number=page_num,
            text=page_text,
            section_heading=page_heading or current_heading,
        ))

    pdf.close()
    return doc


def _extract_docx(filename: str, content: bytes) -> RawDocument:
    doc = RawDocument(filename=filename, file_type="docx")
    docx = DocxDocument(io.BytesIO(content))

    # DOCX has no native pages — we simulate pages by grouping paragraphs
    current_heading: Optional[str] = None
    page_paragraphs: list[str] = []
    simulated_page = 1
    para_count = 0
    PARAS_PER_PAGE = 15  # approximate

    for para in docx.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style_name = para.style.name if para.style else ""
        if "Heading" in style_name:
            current_heading = text

        page_paragraphs.append(text)
        para_count += 1

        if para_count >= PARAS_PER_PAGE:
            doc.pages.append(RawPage(
                page_number=simulated_page,
                text="\n".join(page_paragraphs),
                section_heading=current_heading,
            ))
            simulated_page += 1
            page_paragraphs = []
            para_count = 0

    if page_paragraphs:
        doc.pages.append(RawPage(
            page_number=simulated_page,
            text="\n".join(page_paragraphs),
            section_heading=current_heading,
        ))

    return doc


def _extract_txt(filename: str, content: bytes) -> RawDocument:
    doc = RawDocument(filename=filename, file_type="txt")
    text = content.decode("utf-8", errors="replace")
    lines = text.split("\n")

    LINES_PER_PAGE = 50
    for i in range(0, max(len(lines), 1), LINES_PER_PAGE):
        chunk_lines = lines[i:i + LINES_PER_PAGE]
        page_text = "\n".join(chunk_lines).strip()
        if page_text:
            doc.pages.append(RawPage(
                page_number=(i // LINES_PER_PAGE) + 1,
                text=page_text,
            ))

    if not doc.pages:
        doc.pages.append(RawPage(page_number=1, text=text))

    return doc
