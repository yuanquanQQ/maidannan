from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

CODE_RE = re.compile(r"^[A-Z0-9-]{4,32}$")


def normalize_code(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip().upper()
    if not value:
        return None
    if not CODE_RE.fullmatch(value):
        raise ValueError("编号只能是 4-32 位大写字母、数字或连字符")
    return value


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)


class UserBrief(BaseModel):
    id: str
    display_name: str


class UserOut(BaseModel):
    id: str
    username: str
    display_name: str
    role: str

    model_config = ConfigDict(from_attributes=True)


class ParticipantCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    code: str | None = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("姓名不能为空")
        return value

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str | None) -> str | None:
        return normalize_code(value)


class ParticipantUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    code: str | None = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("姓名不能为空")
        return value

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str | None) -> str | None:
        return normalize_code(value)

    @model_validator(mode="after")
    def at_least_one(self) -> ParticipantUpdate:
        if self.name is None and self.email is None and self.code is None:
            raise ValueError("至少提供一个要修改的字段")
        return self


class ParticipantOut(BaseModel):
    id: str
    code: str
    name: str
    email: str
    checked_in: bool
    checked_in_at: str | None = None
    checked_in_by: str | None = None
    stage_status: str | None = None


class ParticipantListOut(BaseModel):
    items: list[ParticipantOut]
    total: int
    page: int
    page_size: int


class ParticipantBrief(BaseModel):
    id: str
    code: str
    name: str


class LookupRequest(BaseModel):
    qr_token: str | None = None
    code: str | None = None

    @field_validator("qr_token")
    @classmethod
    def clean_qr(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("code")
    @classmethod
    def clean_code(cls, value: str | None) -> str | None:
        return normalize_code(value)

    @model_validator(mode="after")
    def exactly_one(self) -> LookupRequest:
        if bool(self.qr_token) == bool(self.code):
            raise ValueError("qr_token 和 code 必须二选一")
        return self


class CheckInInfo(BaseModel):
    checked_in_at: str
    operator_name: str


class StageInfo(BaseModel):
    status: str
    position: int | None = None
    queue_no: int


class LookupOut(BaseModel):
    participant: ParticipantBrief
    checked_in: bool
    check_in: CheckInInfo | None = None
    stage: StageInfo | None = None


class CheckInCreate(BaseModel):
    participant_id: str
    source: Literal["qr", "manual"] = "manual"
    note: str | None = Field(default=None, max_length=255)


class CheckInOut(BaseModel):
    id: str
    participant: ParticipantBrief
    checked_in_at: str
    operator: UserBrief
    source: str


class StageQueueCreate(BaseModel):
    participant_id: str


class StageEntryOut(BaseModel):
    id: str
    queue_no: int
    status: str
    position: int | None = None
    queued_at: str
    called_at: str | None = None
    completed_at: str | None = None


class StageQueueOut(BaseModel):
    entry: StageEntryOut
    participant: ParticipantBrief


class CurrentOnStage(BaseModel):
    entry_id: str
    participant: ParticipantBrief
    called_at: str | None = None


class StageStateOut(BaseModel):
    version: int = 0
    current: CurrentOnStage | None = None
    waiting_count: int = 0
    completed_count: int = 0


class CallNextOut(BaseModel):
    current: CurrentOnStage | None = None
    waiting_count: int = 0


class CompleteOut(BaseModel):
    entry_id: str
    status: str
    completed_at: str | None = None
    participant: ParticipantBrief


class StatsOut(BaseModel):
    total: int
    checked_in: int
    not_checked_in: int
    waiting: int
    on_stage: int
    completed: int
    as_of: str


class HealthOut(BaseModel):
    status: str