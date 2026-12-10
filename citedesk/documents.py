import io
import re
from pypdf import PdfReader


class DocumentError(ValueError):
    pass


def safe_name(name):
    name = (name or "document").replace("\\", "/").rsplit("/", 1)[-1]
    return re.sub(r"[^\w. ()-]", "_", name, flags=re.UNICODE)[:100] or "document"


def extract_pages(data, filename, settings):
    suffix = filename.rsplit(".", 1)[-1].lower()
    if suffix == "pdf":
        if not data.startswith(b"%PDF-"):
            raise DocumentError("The file does not have a PDF signature.")
        try:
            reader = PdfReader(io.BytesIO(data), strict=True)
            if reader.is_encrypted:
                raise DocumentError("Encrypted PDFs are not supported.")
            if len(reader.pages) > settings.max_pages:
                raise DocumentError("This demo accepts at most 80 PDF pages.")
            pages = []
            count = 0
            for index, page in enumerate(reader.pages, 1):
                # Bound inflated page streams before text extraction.
                contents = page.get_contents()
                if contents and len(contents.get_data()) > 2 * 1024 * 1024:
                    raise DocumentError("A PDF page stream exceeds the demo limit.")
                text = page.extract_text() or ""
                count += len(text)
                if count > settings.max_characters:
                    raise DocumentError("Extracted text exceeds the demo limit.")
                if text.strip():
                    pages.append((index, text))
        except DocumentError:
            raise
        except Exception:
            raise DocumentError("The PDF could not be read as a supported text document.") from None
    elif suffix in {"txt", "md"}:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeError:
            raise DocumentError("Text and Markdown files must use UTF-8.") from None
        if "\x00" in text:
            raise DocumentError("Binary text files are not supported.")
        if len(text) > settings.max_characters:
            raise DocumentError("Text exceeds the demo limit.")
        pages = [(1, text)]
    else:
        raise DocumentError("Choose a PDF, Markdown or plain text file.")
    pages = [(number, re.sub(r"[ \t]+", " ", text).strip()) for number, text in pages if text.strip()]
    if not pages:
        raise DocumentError("No readable text was found. Scanned PDFs need OCR first.")
    return pages


def chunk_pages(pages, size=500, overlap=70):
    chunks = []
    for page, text in pages:
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            if end < len(text):
                boundary = max(text.rfind("\n", start + size // 2, end), text.rfind(". ", start + size // 2, end))
                if boundary > start:
                    end = boundary + 1
            body = text[start:end].strip()
            if body:
                chunks.append({"page": page, "text": body, "start": start, "end": end})
            if end == len(text):
                break
            start = max(start + 1, end - overlap)
    return chunks
