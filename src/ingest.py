"""Load documents from a directory and split them into overlapping chunks."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import List
from pathlib import Path

from . import config


@dataclass
class Chunk:
    id: str
    text: str
    source: str
    entities: List[str] = field(default_factory=list)


def _split_sentences(text: str) -> List[str]:
    # Simple sentence splitter; good enough for chunk boundaries.
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s for s in sentences if s]


def chunk_text(text: str, size: int = config.CHUNK_SIZE_CHARS,
                overlap: int = config.CHUNK_OVERLAP_CHARS) -> List[str]:
    """Chunk by sentence, packing sentences up to `size` chars with `overlap` carry-over."""
    sentences = _split_sentences(text)
    chunks: List[str] = []
    current: List[str] = []
    current_len = 0

    for sent in sentences:
        if current_len + len(sent) > size and current:
            chunks.append(" ".join(current))
            # carry over trailing sentences to build overlap
            overlap_sents: List[str] = []
            overlap_len = 0
            for s in reversed(current):
                if overlap_len + len(s) > overlap:
                    break
                overlap_sents.insert(0, s)
                overlap_len += len(s)
            current = overlap_sents
            current_len = overlap_len
        current.append(sent)
        current_len += len(sent)

    if current:
        chunks.append(" ".join(current))

    return chunks


def extract_text_from_pdf(filepath: str) -> str:
    """Extract text from PDF file. Handles both text-based and scanned PDFs."""
    try:
        from PyPDF2 import PdfReader
        text = []
        with open(filepath, 'rb') as f:
            reader = PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
        
        extracted = '\n'.join(text)
        
        # If no text extracted, try OCR
        if not extracted.strip():
            print(f"No text extracted from PDF, attempting OCR...")
            extracted = extract_text_from_pdf_ocr(filepath)
        
        return extracted if extracted.strip() else None
    except Exception as e:
        print(f"Error extracting PDF {filepath}: {e}")
        return None


def extract_text_from_pdf_ocr(filepath: str) -> str:
    """Extract text from scanned PDF using OCR."""
    try:
        import pytesseract
        from pdf2image import convert_from_path
        
        print("Converting PDF pages to images for OCR...")
        images = convert_from_path(filepath)
        
        text = []
        for i, image in enumerate(images):
            print(f"Processing page {i + 1}/{len(images)} with OCR...")
            page_text = pytesseract.image_to_string(image)
            if page_text.strip():
                text.append(page_text)
        
        result = '\n'.join(text)
        print(f"OCR extraction complete. Extracted {len(result)} characters.")
        return result
    except ImportError:
        print("Warning: pytesseract or pdf2image not installed. Cannot process scanned PDFs.")
        return ""
    except Exception as e:
        print(f"Error during OCR extraction: {e}")
        return ""


def extract_text_from_docx(filepath: str) -> str:
    """Extract text from DOCX file."""
    try:
        from docx import Document
        doc = Document(filepath)
        text = []
        for para in doc.paragraphs:
            if para.text.strip():
                text.append(para.text)
        result = '\n'.join(text)
        return result if result.strip() else None
    except Exception as e:
        print(f"Error extracting DOCX {filepath}: {e}")
        return None


def extract_text_from_markdown(filepath: str) -> str:
    """Extract text from Markdown file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        print(f"Error extracting Markdown {filepath}: {e}")
        return None


def extract_text_from_txt(filepath: str) -> str:
    """Extract text from TXT file."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except Exception as e:
        print(f"Error extracting TXT {filepath}: {e}")
        return None


def extract_text_from_file(filepath: str, filename: str) -> str:
    """Extract text from any supported file format."""
    ext = Path(filename).suffix.lower()
    
    if ext == '.pdf':
        return extract_text_from_pdf(filepath)
    elif ext == '.docx':
        return extract_text_from_docx(filepath)
    elif ext == '.md':
        return extract_text_from_markdown(filepath)
    elif ext == '.txt':
        return extract_text_from_txt(filepath)
    else:
        # Try reading as text
        return extract_text_from_txt(filepath)


def load_documents(docs_dir: str) -> List[Chunk]:
    """Read every document file in docs_dir (.txt, .pdf, .md, .docx), chunk it, and return Chunk records."""
    chunks: List[Chunk] = []
    supported_formats = ('.txt', '.pdf', '.md', '.docx')
    
    for fname in sorted(os.listdir(docs_dir)):
        if not fname.lower().endswith(supported_formats):
            continue
        
        path = os.path.join(docs_dir, fname)
        text = extract_text_from_file(path, fname)
        
        if not text or not text.strip():
            print(f"Warning: Could not extract text from {fname}")
            continue
        
        for i, piece in enumerate(chunk_text(text)):
            chunks.append(Chunk(id=f"{fname}::chunk{i}", text=piece, source=fname))
    
    return chunks
