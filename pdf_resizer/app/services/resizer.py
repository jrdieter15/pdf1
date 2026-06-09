"""PDF resizing service.

This module uses PyMuPDF to transform PDF pages into a target page size and
pikepdf to optionally compress output streams.
"""
import io
from typing import Literal

import fitz
import pikepdf

SIZE_PRESETS = {
    "A3": (297.0, 420.0),
    "A4": (210.0, 297.0),
    "A5": (148.0, 210.0),
    "A6": (105.0, 148.0),
    "LETTER": (215.9, 279.4),
    "LEGAL": (215.9, 355.6),
    "TABLOID": (279.4, 431.8),
    "6X9": (152.4, 228.6),
    "5X8": (127.0, 203.2),
    "4X6": (101.6, 152.4),
}

ResizeMode = Literal["fit", "fill", "stretch"]


def mm_to_points(mm: float) -> float:
    return float(mm) * 72.0 / 25.4


def compress_pdf_bytes(pdf_bytes: bytes) -> bytes:
    with pikepdf.open(io.BytesIO(pdf_bytes)) as pdf:
        out = io.BytesIO()
        pdf.save(out, optimize_streams=True, compress_streams=True)
        return out.getvalue()


def _get_target_content_rect(
    page_width_points: float,
    page_height_points: float,
    margin_mm: float,
) -> tuple[float, float, float]:
    margin_points = mm_to_points(margin_mm)
    content_width = page_width_points - margin_points * 2
    content_height = page_height_points - margin_points * 2
    if content_width <= 0 or content_height <= 0:
        raise ValueError("Margins are too large for the selected page size.")
    return content_width, content_height, margin_points


def _extract_page_override(page_index: int, per_page_overrides: dict | None):
    if not per_page_overrides:
        return None
    override = per_page_overrides.get(str(page_index))
    if override is None:
        override = per_page_overrides.get(page_index)
    if not isinstance(override, dict):
        return None
    return override


def resize_pdf_bytes(
    pdf_bytes: bytes,
    width_mm: float,
    height_mm: float,
    mode: ResizeMode = "fit",
    margin_mm: float = 0.0,
    dpi: int = 300,
    compress: bool = False,
    per_page_overrides: dict | None = None,
) -> bytes:
    if width_mm <= 0 or height_mm <= 0:
        raise ValueError("Target width and height must be positive values.")
    if margin_mm < 0:
        raise ValueError("Margin must be zero or a positive value.")
    if dpi <= 0:
        raise ValueError("DPI must be a positive integer.")

    with fitz.open(stream=pdf_bytes, filetype="pdf") as source_pdf:
        output_pdf = fitz.open()
        for page_index in range(len(source_pdf)):
            page = source_pdf.load_page(page_index)
            page_override = _extract_page_override(page_index, per_page_overrides)

            page_width_points = mm_to_points(width_mm)
            page_height_points = mm_to_points(height_mm)
            page_margin_mm = margin_mm
            page_mode = mode

            if page_override is not None:
                page_width_points = mm_to_points(page_override.get("width_mm", width_mm))
                page_height_points = mm_to_points(page_override.get("height_mm", height_mm))
                page_margin_mm = page_override.get("margin_mm", margin_mm)
                page_mode = page_override.get("mode", mode)

            content_width, content_height, margin_points = _get_target_content_rect(
                page_width_points, page_height_points, page_margin_mm
            )

            src_width = page.rect.width
            src_height = page.rect.height

            if page_mode == "stretch":
                scale_x = content_width / src_width
                scale_y = content_height / src_height
            else:
                fit_scale_x = content_width / src_width
                fit_scale_y = content_height / src_height
                if page_mode == "fit":
                    scale_x = scale_y = min(fit_scale_x, fit_scale_y)
                else:
                    scale_x = scale_y = max(fit_scale_x, fit_scale_y)

            scaled_width = src_width * scale_x
            scaled_height = src_height * scale_y
            offset_x = margin_points + (content_width - scaled_width) / 2
            offset_y = margin_points + (content_height - scaled_height) / 2

            dest_rect = fitz.Rect(
                offset_x,
                offset_y,
                offset_x + scaled_width,
                offset_y + scaled_height,
            )

            new_page = output_pdf.new_page(width=page_width_points, height=page_height_points)
            new_page.show_pdf_page(dest_rect, source_pdf, page_index)

        output_bytes = output_pdf.write()

    if compress:
        output_bytes = compress_pdf_bytes(output_bytes)
    return output_bytes


def generate_preview_png(pdf_bytes: bytes, dpi: int = 150, page_number: int = 0) -> bytes:
    if dpi <= 0:
        raise ValueError("Preview DPI must be a positive integer.")
    with fitz.open(stream=pdf_bytes, filetype="pdf") as source_pdf:
        if page_number < 0 or page_number >= len(source_pdf):
            raise ValueError("Preview page number is out of range.")
        page = source_pdf.load_page(page_number)
        zoom = dpi / 72.0
        matrix = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        return pix.tobytes("png")


def resolve_size_preset(preset: str) -> tuple[float, float]:
    normalized = preset.strip().upper().replace(" ", "").replace('"', "")
    if normalized not in SIZE_PRESETS:
        raise ValueError(f"Unknown page size preset: {preset}")
    return SIZE_PRESETS[normalized]
