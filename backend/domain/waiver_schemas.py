from typing import Annotated

from pydantic import BaseModel, ConfigDict, FiniteFloat, StringConstraints

_Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class GrantWaiver(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: _Code
    profile: _Code
    approved: list[str]
    limit: FiniteFloat


class RevokeWaiver(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quota: _Code
