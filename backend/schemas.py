from typing import Optional
from pydantic import BaseModel, Field


class ComplaintCreate(BaseModel):
    text: str = Field(..., min_length=4, max_length=2000)
    ward: str = Field(..., min_length=1, max_length=100)


class ComplaintUpdate(BaseModel):
    status: Optional[str] = None
    department: Optional[str] = None
    cc_department: Optional[str] = None
    clear_cc: Optional[bool] = False
    needs_review: Optional[bool] = None


class SemanticSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    top_k: int = Field(default=10, ge=1, le=50)
