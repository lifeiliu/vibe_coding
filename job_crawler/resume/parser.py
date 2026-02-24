from pathlib import Path

import pdfplumber
from docx import Document


def extract_resume_text(resume_path: str) -> str:
    path = Path(resume_path)
    if not path.exists():
        raise FileNotFoundError(f"Resume not found: {resume_path}")

    if path.suffix.lower() == ".pdf":
        return _extract_pdf(path)
    elif path.suffix.lower() == ".docx":
        return _extract_docx(path)
    else:
        raise ValueError(f"Unsupported resume format: {path.suffix}. Use .pdf or .docx")


def _extract_pdf(path: Path) -> str:
    lines = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text(x_tolerance=3, y_tolerance=3)
            if text:
                lines.append(text.strip())
    result = "\n".join(lines)
    if not result.strip():
        raise ValueError(
            f"Could not extract text from {path.name}. "
            "Try re-exporting the PDF as 'Save as PDF' from Word or Google Docs."
        )
    return result


def _extract_docx(path: Path) -> str:
    doc = Document(str(path))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    paragraphs.append(cell.text.strip())
    return "\n".join(paragraphs)
