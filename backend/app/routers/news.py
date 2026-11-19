from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.utils import normalize_datetime
from app.models import NewsHighlight
from app.schemas import NewsHighlightResponse

router = APIRouter(prefix="/news", tags=["News"])


@router.get(
    "",
    response_model=list[NewsHighlightResponse],
    summary="Últimas da Cidade (Agora Laguna)",
    description="Lista manchetes em destaque ativas ordenadas da mais recente para a mais antiga.",
)
def list_news_highlights(
    limit: int = Query(default=6, ge=1, le=50, description="Quantidade máxima de manchetes"),
    db: Session = Depends(get_db),
):
    news_items = (
        db.query(NewsHighlight)
        .filter(NewsHighlight.is_active == True)  # noqa: E712
        .all()
    )

    news_items.sort(
        key=lambda item: normalize_datetime(item.published_at or item.created_at).timestamp(),
        reverse=True,
    )

    return [NewsHighlightResponse.model_validate(item) for item in news_items[:limit]]
