"""Pagination helpers — prefer src.schemas.common.Page for API responses."""

# Re-export from schemas for backwards compatibility inside core utilities
from src.schemas.common import CursorPage, Page, PageParams

__all__ = ["Page", "CursorPage", "PageParams"]
