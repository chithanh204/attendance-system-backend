from pydantic import BaseModel


class ConfirmRequest(BaseModel):
    """Schema nhan du lieu confirm tu FE, gom action va employee_id neu can."""

    recognition_log_id: int
    action: str
    employee_id: int | None = None


class ConfirmResponse(BaseModel):
    """Schema tra ket qua confirm don gian cho FE."""

    success: bool
    message: str | None = None


class Candidate(BaseModel):
    """Schema ung vien goi y cho FE chon lai khi can review."""

    employee_id: int
    score: float


class EmployeeBasic(BaseModel):
    """Schema thong tin nhan vien co ban tra ve cho FE."""

    id: int
    full_name: str


class RecognizeResponse(BaseModel):
    """Schema ket qua nhan dien khuon mat tra ve tu API recognize."""

    label: str
    recognition_log_id: int | None = None
    employee: EmployeeBasic | None = None
    score: float | None = None
    candidates: list[Candidate] | None = None
