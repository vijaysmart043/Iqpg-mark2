from io import BytesIO


def extract_text_from_pdf(pdf_path: str) -> str:
    try:
        from pypdf import PdfReader

        with open(pdf_path, "rb") as f:
            reader = PdfReader(f)
            parts = []
            for page in reader.pages:
                page_text = page.extract_text() or ""
                if page_text:
                    parts.append(page_text)
            return "\n".join(parts).strip()
    except Exception:
        pass

    try:
        from pdfminer.high_level import extract_text

        with open(pdf_path, "rb") as f:
            data = f.read()
        return (extract_text(BytesIO(data)) or "").strip()
    except Exception:
        return ""

