from fastapi import APIRouter, Depends

from core.auth import actor, allow
from core.audit import record
from core.db import transaction
from domain import waiver_service as service
from domain.waiver_schemas import GrantWaiver, RevokeWaiver

router = APIRouter()


@router.get('/waivers')
def list_waivers(user=Depends(actor)):
    with transaction() as conn:
        return service.list_grants(conn)


@router.post('/waivers/grant')
def grant(data: GrantWaiver, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.grant(conn, user, data)
        record(conn, user, 'waivers.grant')
        return output


@router.post('/waivers/revoke')
def revoke(data: RevokeWaiver, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.revoke(conn, user, data)
        record(conn, user, 'waivers.revoke')
        return output
