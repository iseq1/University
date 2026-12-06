"""Типизированные модели выходного результата."""
from typing import Any, Literal
from pydantic import BaseModel, Field

class SegmentResult(BaseModel):
    segment_id: int
    bbox: list[int]
    color_rgb: list[int] | None = None
    color_hex: str | None = None
    height_px: int
    ocr_percentage: float | None = None
    geometry_percentage: float | None = None
    calculated_percentage: float | None = None
    selected_percentage: float | None = None
    source: str = "unknown"
    confidence: float | None = None
    raw_ocr_text: str | None = None
    warnings: list[str] = Field(default_factory=list)

class ColumnResult(BaseModel):
    column_id: int
    bbox: list[int]
    label: str | None = None
    bottom_value: str | None = None
    segments: list[SegmentResult] = Field(default_factory=list)

class ChartResult(BaseModel):
    chart_id: str
    slide_number: int
    source_type: Literal["native_chart", "embedded_image", "rendered_slide", "unknown"]
    image_path: str | None = None
    width: int
    height: int
    column_count: int = 0
    segment_count: int = 0
    columns: list[ColumnResult] = Field(default_factory=list)
    detector: str = "not_run"
    ocr_engine: str = "not_available"
    warnings: list[str] = Field(default_factory=list)
    native_data: dict[str, Any] | None = None

class SlideResult(BaseModel):
    slide_number: int
    status: str
    charts: list[ChartResult] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)

class PresentationResult(BaseModel):
    schema_version: str = "1.0"
    presentation: str
    processing_info: dict[str, Any] = Field(default_factory=dict)
    slides: list[SlideResult] = Field(default_factory=list)
    summary: dict[str, int] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
