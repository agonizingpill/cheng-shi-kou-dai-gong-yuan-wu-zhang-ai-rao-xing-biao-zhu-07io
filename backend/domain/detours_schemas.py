from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

_Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class SubmitDetour(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: _Code
    token: _Code
    entrance: _Code
    walk_m: int


class WithdrawDetour(BaseModel):
    model_config = ConfigDict(extra="forbid")
    detour: _Code
    reason: _Code


class ExplainDetour(BaseModel):
    model_config = ConfigDict(extra="forbid")
    detour: _Code
