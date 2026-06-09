import json
from typing import Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from fastapi.responses import Response

from ..core.settings import settings
from ..services.conversion import convert_to_pdf_bytes
from ..services.merge import merge_pdf_bytes
from ..services.rate_limiter import HighDpiRateLimiter
from ..services.resizer import generate_preview_png, resize_pdf_bytes, resolve_size_preset
from ..services.storage import retrieve_temporary_file, store_temporary_file

router = APIRouter()
high_dpi_rate_limiter = HighDpiRateLimiter(settings.high_dpi_rate_limit_per_minute, settings.rate_limit_window_seconds)


def _validate_upload_size(data: bytes) -> None:
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Upload exceeds maximum size of {settings.max_upload_mb} MB.")


def _build_resize_settings(size: Optional[str], orientation: str, width_mm: Optional[float], height_mm: Optional[float]) -> tuple[float, float]:
    if width_mm is not None and height_mm is not None:
        return width_mm, height_mm
    if size is not None:
        width_mm, height_mm = resolve_size_preset(size)
        if orientation == "landscape":
            width_mm, height_mm = height_mm, width_mm
        return width_mm, height_mm
    return 210.0, 297.0


@router.post("/resize")
async def resize(
    files: list[UploadFile] = File([]),
    size: Optional[str] = Form(None, description="Standard page size preset."),
    orientation: str = Form("portrait", regex="^(portrait|landscape)$"),
    width_mm: Optional[float] = Form(None, gt=0.0),
    height_mm: Optional[float] = Form(None, gt=0.0),
    mode: str = Form("fit", regex="^(fit|fill|stretch)$"),
    margin_mm: float = Form(0.0, ge=0.0),
    dpi: int = Form(settings.default_dpi, gt=0),
    compress: bool = Form(False),
    per_page_overrides: Optional[str] = Form(None),
):
    if not files:
        raise HTTPException(status_code=400, detail="At least one file is required.")

    pdf_documents = []
    for upload in files:
        data = await upload.read()
        _validate_upload_size(data)
        try:
            pdf_documents.append(convert_to_pdf_bytes(data, upload.filename))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    if len(pdf_documents) > 1:
        data = merge_pdf_bytes(pdf_documents)
    else:
        data = pdf_documents[0]

    width_mm, height_mm = _build_resize_settings(size, orientation, width_mm, height_mm)
    overrides = {}
    if per_page_overrides:
        try:
            parsed = json.loads(per_page_overrides)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="per_page_overrides must be valid JSON.")
        if not isinstance(parsed, dict):
            raise HTTPException(status_code=400, detail="per_page_overrides must be a JSON object.")
        overrides = parsed

    if dpi > settings.max_dpi:
        raise HTTPException(status_code=400, detail=f"DPI exceeds maximum allowed value of {settings.max_dpi}.")

    high_dpi_warning = False
    if dpi >= settings.high_dpi_warning_threshold:
        if not high_dpi_rate_limiter.allow():
            raise HTTPException(status_code=429, detail="Rate limit exceeded for high-DPI jobs.")
        high_dpi_warning = True

    try:
        out_bytes = resize_pdf_bytes(
            data,
            width_mm=width_mm,
            height_mm=height_mm,
            mode=mode,
            margin_mm=margin_mm,
            dpi=dpi,
            compress=compress,
            per_page_overrides=overrides,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Unexpected error resizing PDF")

    headers = {
        "Content-Disposition": "attachment; filename=\"resized.pdf\"",
        "X-Output-Length": str(len(out_bytes)),
    }
    if high_dpi_warning:
        headers["X-High-DPI-Warning"] = "True"

    return Response(content=out_bytes, media_type="application/pdf", headers=headers)


@router.post("/merge")
async def merge(
    files: list[UploadFile] = File(...),
):
    if not files:
        raise HTTPException(status_code=400, detail="At least one file is required.")

    pdf_documents = []
    for upload in files:
        data = await upload.read()
        _validate_upload_size(data)
        try:
            pdf_documents.append(convert_to_pdf_bytes(data, upload.filename))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    try:
        out_bytes = merge_pdf_bytes(pdf_documents)
    except Exception:
        raise HTTPException(status_code=500, detail="Unexpected error merging PDFs")

    return Response(
        content=out_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=\"merged.pdf\""},
    )


@router.post("/share")
async def share(
    file: UploadFile = File(...),
    ttl_seconds: int = Form(settings.shared_link_ttl_seconds, ge=60),
):
    data = await file.read()
    _validate_upload_size(data)
    try:
        pdf_bytes = convert_to_pdf_bytes(data, file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    token = store_temporary_file(pdf_bytes, ttl_seconds=ttl_seconds)
    return {"token": token, "expires_in": ttl_seconds}


@router.get("/share/{token}")
async def shared_file(token: str):
    file_bytes = retrieve_temporary_file(token)
    if file_bytes is None:
        raise HTTPException(status_code=404, detail="Shared file not found or expired.")

    return Response(
        content=file_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=\"shared-{token}.pdf\""},
    )


@router.post("/share-result")
async def share_result(
    files: list[UploadFile] = File([]),
    size: Optional[str] = Form(None, description="Standard page size preset."),
    orientation: str = Form("portrait", regex="^(portrait|landscape)$"),
    width_mm: Optional[float] = Form(None, gt=0.0),
    height_mm: Optional[float] = Form(None, gt=0.0),
    mode: str = Form("fit", regex="^(fit|fill|stretch)$"),
    margin_mm: float = Form(0.0, ge=0.0),
    dpi: int = Form(settings.default_dpi, gt=0),
    compress: bool = Form(False),
    per_page_overrides: Optional[str] = Form(None),
    ttl_seconds: int = Form(settings.shared_link_ttl_seconds, ge=60),
):
    if not files:
        raise HTTPException(status_code=400, detail="At least one file is required.")

    pdf_documents = []
    for upload in files:
        data = await upload.read()
        _validate_upload_size(data)
        try:
            pdf_documents.append(convert_to_pdf_bytes(data, upload.filename))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    if len(pdf_documents) > 1:
        data = merge_pdf_bytes(pdf_documents)
    else:
        data = pdf_documents[0]

    width_mm, height_mm = _build_resize_settings(size, orientation, width_mm, height_mm)
    overrides = {}
    if per_page_overrides:
        try:
            parsed = json.loads(per_page_overrides)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="per_page_overrides must be valid JSON.")
        if not isinstance(parsed, dict):
            raise HTTPException(status_code=400, detail="per_page_overrides must be a JSON object.")
        overrides = parsed

    if dpi > settings.max_dpi:
        raise HTTPException(status_code=400, detail=f"DPI exceeds maximum allowed value of {settings.max_dpi}.")

    if dpi >= settings.high_dpi_warning_threshold and not high_dpi_rate_limiter.allow():
        raise HTTPException(status_code=429, detail="Rate limit exceeded for high-DPI jobs.")

    try:
        result_bytes = resize_pdf_bytes(
            data,
            width_mm=width_mm,
            height_mm=height_mm,
            mode=mode,
            margin_mm=margin_mm,
            dpi=dpi,
            compress=compress,
            per_page_overrides=overrides,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Unexpected error resizing PDF")

    token = store_temporary_file(result_bytes, ttl_seconds=ttl_seconds)
    return {"token": token, "expires_in": ttl_seconds}


@router.post("/preview")
async def preview(
    file: UploadFile = File(...),
    dpi: int = Form(150, gt=0),
    page_number: int = Form(0, ge=0),
):
    data = await file.read()
    _validate_upload_size(data)
    try:
        pdf_data = convert_to_pdf_bytes(data, file.filename)
        image_bytes = generate_preview_png(pdf_data, dpi=dpi, page_number=page_number)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Unexpected error generating preview")

    return Response(content=image_bytes, media_type="image/png")
