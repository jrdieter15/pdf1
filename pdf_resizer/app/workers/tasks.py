from ..services.conversion import convert_to_pdf_bytes
from ..services.merge import merge_pdf_bytes
from ..services.resizer import resize_pdf_bytes
from ..services.storage import store_temporary_file


def resize_job(
    file_bytes: bytes,
    filename: str,
    width_mm: float,
    height_mm: float,
    mode: str,
    margin_mm: float,
    dpi: int,
    compress: bool,
    per_page_overrides: dict | None = None,
) -> str:
    pdf_bytes = convert_to_pdf_bytes(file_bytes, filename)
    output_bytes = resize_pdf_bytes(
        pdf_bytes,
        width_mm=width_mm,
        height_mm=height_mm,
        mode=mode,
        margin_mm=margin_mm,
        dpi=dpi,
        compress=compress,
        per_page_overrides=per_page_overrides,
    )
    return store_temporary_file(output_bytes)


def merge_job(files: list[tuple[bytes, str]]) -> bytes:
    converted = [convert_to_pdf_bytes(data, filename) for data, filename in files]
    return merge_pdf_bytes(converted)
