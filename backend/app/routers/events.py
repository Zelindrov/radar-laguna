from datetime import datetime, time, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rate_limit import SlidingWindowRateLimiter, get_client_ip
from app.core.utils import LAGUNA_TZ, normalize_datetime
from app.models import Event
from app.schemas import EventCreate, EventPublic

router = APIRouter(prefix="/events", tags=["Events"])

# Trava anti-spam: máximo 3 envios públicos de eventos por IP a cada 5 minutos
event_submit_limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=300)

FREE_KEYWORDS = ("gratuit", "grátis", "gratis", "free", "aberto", "franca", "0,00")


def _is_free_ticket(ticket_info: Optional[str]) -> bool:
    """Identifica se o campo textual ticket_info indica entrada gratuita."""
    if not ticket_info:
        return False
    normalized = ticket_info.strip().lower()
    return normalized == "0" or any(kw in normalized for kw in FREE_KEYWORDS)


@router.get(
    "",
    response_model=list[EventPublic],
    summary="Listar eventos aprovados de Laguna",
    description="Lista eventos públicos futuros aprovados, ordenados cronologicamente, com filtros opcionais.",
)
def list_events(
    category: Optional[str] = Query(default=None, description="Filtrar por categoria"),
    neighborhood: Optional[str] = Query(default=None, description="Filtrar por bairro ou local"),
    is_free: Optional[bool] = Query(default=None, description="Filtrar apenas eventos gratuitos (true) ou pagos (false)"),
    weekend_only: bool = Query(default=False, description="Filtrar eventos da sexta até domingo da semana atual"),
    db: Session = Depends(get_db),
):
    query = db.query(Event).filter(Event.status == "approved")

    if category:
        query = query.filter(Event.category.ilike(category.strip()))

    if neighborhood:
        term = f"%{neighborhood.strip()}%"
        query = query.filter(
            or_(Event.location_name.ilike(term), Event.address.ilike(term))
        )

    events = query.all()

    today_local = datetime.now(LAGUNA_TZ).date()
    today_start_utc = datetime.combine(today_local, time.min, tzinfo=LAGUNA_TZ).astimezone(timezone.utc)

    if weekend_only:
        friday_date = today_local + timedelta(days=(4 - today_local.weekday()))
        sunday_date = friday_date + timedelta(days=2)
        weekend_start_utc = datetime.combine(friday_date, time.min, tzinfo=LAGUNA_TZ).astimezone(timezone.utc)
        weekend_end_utc = datetime.combine(sunday_date, time.max, tzinfo=LAGUNA_TZ).astimezone(timezone.utc)
    else:
        weekend_start_utc = None
        weekend_end_utc = None

    filtered: list[Event] = []
    for event in events:
        start_utc = normalize_datetime(event.start_date)

        # Apenas eventos a partir da data atual
        if start_utc < today_start_utc:
            continue

        if weekend_only and weekend_start_utc and weekend_end_utc:
            if not (weekend_start_utc <= start_utc <= weekend_end_utc):
                continue

        if is_free is True and not _is_free_ticket(event.ticket_info):
            continue
        if is_free is False and (not event.ticket_info or _is_free_ticket(event.ticket_info)):
            continue

        filtered.append(event)

    filtered.sort(key=lambda e: normalize_datetime(e.start_date))
    return [EventPublic.model_validate(e) for e in filtered]


@router.post(
    "",
    response_model=EventPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Divulgar Festa ou Evento",
    description="Envio público de evento para moderação. Salvo sempre com status 'pending' e contato oculto.",
)
def submit_event(event_in: EventCreate, request: Request, db: Session = Depends(get_db)):
    event_submit_limiter.check_and_record(
        get_client_ip(request),
        detail="Limite de envios atingido. Aguarde alguns minutos antes de enviar outro evento.",
    )

    new_event = Event(
        title=event_in.title.strip(),
        description=event_in.description,
        category=event_in.category.strip() if event_in.category else None,
        location_name=event_in.location_name.strip(),
        address=event_in.address,
        start_date=event_in.start_date,
        end_date=event_in.end_date,
        ticket_info=event_in.ticket_info,
        image_url=event_in.image_url,
        source_url=event_in.source_url,
        submitter_name=event_in.submitter_name,
        submitter_contact=event_in.submitter_contact,
        status="pending",  # Sempre forçado para moderação
    )
    db.add(new_event)
    db.commit()
    db.refresh(new_event)

    return EventPublic.model_validate(new_event)
