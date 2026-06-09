from pydantic import BaseModel, Field


class ResizeRequest(BaseModel):
    width_mm: float = Field(210.0, gt=0.0)
    height_mm: float = Field(297.0, gt=0.0)
    mode: str = Field("fit", regex="^(fit|fill|stretch)$")
    margin_mm: float = Field(0.0, ge=0.0)
    dpi: int = Field(300, gt=0)
    compress: bool = False


class ResizeResponse(BaseModel):
    result_bytes_len: int
