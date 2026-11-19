from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.utils import normalize_datetime
from app.models import CityNotice
from app.schemas import CityNoticeResponse

router = APIRouter(prefix="/notices", tags=["Notices"])

PRIORITY_ORDER = {"urgent": 0, "high": 1, "normal": 2, "low": 3}


@router.get(
    "",
    response_model=list[CityNoticeResponse],
    summary="Listar avisos e plantões ativos da cidade",
    description="Retorna avisos públicos ativos cuja validade não expirou, com filtro opcional por tipo (pharmacy, traffic, utility).",
)
def list_active_notices(
    notice_type: Optional[str] = Query(
        default=None,
        description="Filtrar por categoria/tipo: pharmacy, traffic, utility",
    ),
    db: Session = Depends(get_db),
):
    query = db.query(CityNotice).filter(CityNotice.is_active == True)  # noqa: E712

    if notice_type:
        query = query.filter(CityNotice.category.ilike(notice_type.strip()))

    notices = query.all()
    now_utc = datetime.now(timezone.utc)

    active_notices: list[CityNotice] = []
    for notice in notices:
        if notice.valid_until is None or normalize_datetime(notice.valid_until) >= now_utc:
            active_notices.append(notice)

    active_notices.sort(
        key=lambda n: (
            PRIORITY_ORDER.get(n.priority, 2),
            -normalize_datetime(n.created_at).timestamp(),
        )
    )
    return [CityNoticeResponse.model_validate(n) for n in active_notices]
