import subprocess
import tempfile
from pathlib import Path

import fitz


def _find_soffice() -> str:
    for candidate in ["soffice", "libreoffice"]:
        try:
            subprocess.run([candidate, "--version"], capture_output=True, check=True)
            return candidate
        except (FileNotFoundError, subprocess.CalledProcessError):
            continue
    raise FileNotFoundError("LibreOffice or soffice executable not found.")


def _convert_with_libreoffice(file_bytes: bytes, extension: str) -> bytes:
    with tempfile.TemporaryDirectory() as tmpdir:
        source_path = Path(tmpdir) / f"input.{extension}"
        source_path.write_bytes(file_bytes)
        subprocess.run(
            [_find_soffice(), "--headless", "--convert-to", "pdf", "--outdir", tmpdir, str(source_path)],
            capture_output=True,
            check=True,
        )
        output_pdf = source_path.with_suffix(".pdf")
        if not output_pdf.exists():
            raise ValueError("LibreOffice failed to convert the document to PDF.")
        return output_pdf.read_bytes()


def convert_image_to_pdf(file_bytes: bytes, extension: str) -> bytes:
    doc = fitz.open()
    image_doc = fitz.open(stream=file_bytes, filetype=extension)
    page_rect = image_doc[0].rect
    page = doc.new_page(width=page_rect.width, height=page_rect.height)
    page.insert_image(page.rect, stream=file_bytes)
    return doc.write()


def convert_to_pdf_bytes(file_bytes: bytes, filename: str) -> bytes:
    extension = Path(filename).suffix.lower().lstrip('.')
    if extension in {"pdf", ""}:
        return file_bytes

    if extension in {"docx", "odt", "rtf", "pptx"}:
        return _convert_with_libreoffice(file_bytes, extension)

    if extension in {"png", "jpg", "jpeg", "tif", "tiff", "bmp", "gif"}:
        return convert_image_to_pdf(file_bytes, extension)

    raise ValueError(f"Unsupported conversion input type: {extension}")
