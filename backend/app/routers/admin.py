from datetime import datetime, timezone
from typing import Optional, Type, TypeVar

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import Base, get_db
from app.core.security import get_current_admin
from app.core.utils import normalize_datetime
from app.models import (
    Admin,
    Beach,
    CityNotice,
    Event,
    FerryTariff,
    MonitoredRoute,
    NewsHighlight,
    Place,
)
from app.schemas import (
    AdminSummary,
    BeachCreate,
    BeachResponse,
    BeachUpdate,
    CityNoticeCreate,
    CityNoticeResponse,
    CityNoticeUpdate,
    EventAdminResponse,
    EventStatus,
    EventUpdate,
    FerryTariffCreate,
    FerryTariffResponse,
    FerryTariffUpdate,
    MonitoredRouteCreate,
    MonitoredRouteResponse,
    MonitoredRouteUpdate,
    NewsHighlightCreate,
    NewsHighlightResponse,
    NewsHighlightUpdate,
    PlaceAdminResponse,
    PlaceStatus,
    PlaceUpdate,
)

ModelT = TypeVar("ModelT", bound=Base)

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(get_current_admin)],
)


def _get_or_404(db: Session, model: Type[ModelT], item_id: int, label: str) -> ModelT:
    """Busca registro por ID ou retorna HTTP 404 padronizado."""
    instance = db.query(model).filter(model.id == item_id).first()
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{label} não encontrado(a).",
        )
    return instance


def _apply_updates(instance: ModelT, payload: BaseModel) -> None:
    """Aplica apenas campos explicitamente enviados no payload Pydantic."""
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(instance, field, value)


# -----------------------------------------------------------------------------
# 1. DASHBOARD SUMMARY
# -----------------------------------------------------------------------------
@router.get(
    "/summary",
    response_model=AdminSummary,
    summary="Resumo do painel administrativo",
    description="Retorna contadores de moderação pendente e itens ativos na plataforma.",
)
def get_admin_summary(db: Session = Depends(get_db)):
    now_utc = datetime.now(timezone.utc)

    pending_events = db.query(Event).filter(Event.status == "pending").count()
    pending_places = db.query(Place).filter(Place.status == "pending").count()

    notices = db.query(CityNotice).filter(CityNotice.is_active == True).all()  # noqa: E712
    active_notices = sum(
        1
        for n in notices
        if n.valid_until is None or normalize_datetime(n.valid_until) >= now_utc
    )

    featured_news = db.query(NewsHighlight).filter(NewsHighlight.is_active == True).count()  # noqa: E712

    return AdminSummary(
        pending_events=pending_events,
        pending_places=pending_places,
        active_notices=active_notices,
        featured_news=featured_news,
    )


# -----------------------------------------------------------------------------
# 2. MODERAÇÃO DE EVENTOS
# -----------------------------------------------------------------------------
@router.get(
    "/events",
    response_model=list[EventAdminResponse],
    summary="Listar eventos para moderação",
)
def admin_list_events(
    status_filter: Optional[EventStatus] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    query = db.query(Event)
    if status_filter:
        query = query.filter(Event.status == status_filter)
    events = query.order_by(Event.created_at.desc()).all()
    return [EventAdminResponse.model_validate(e) for e in events]


@router.patch(
    "/events/{event_id}",
    response_model=EventAdminResponse,
    summary="Aprovar, rejeitar ou editar evento",
)
def admin_update_event(
    event_id: int,
    event_in: EventUpdate,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
):
    event = _get_or_404(db, Event, event_id, "Evento")
    _apply_updates(event, event_in)
    event.reviewed_by_id = current_admin.id
    db.commit()
    db.refresh(event)
    return EventAdminResponse.model_validate(event)


@router.delete(
    "/events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir evento",
)
def admin_delete_event(event_id: int, db: Session = Depends(get_db)):
    event = _get_or_404(db, Event, event_id, "Evento")
    db.delete(event)
    db.commit()
    return None


# -----------------------------------------------------------------------------
# 3. MODERAÇÃO DE LUGARES (GUIA LOCAL)
# -----------------------------------------------------------------------------
@router.get(
    "/places",
    response_model=list[PlaceAdminResponse],
    summary="Listar locais para moderação",
)
def admin_list_places(
    status_filter: Optional[PlaceStatus] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    query = db.query(Place)
    if status_filter:
        query = query.filter(Place.status == status_filter)
    places = query.order_by(Place.created_at.desc()).all()
    return [PlaceAdminResponse.model_validate(p) for p in places]


@router.patch(
    "/places/{place_id}",
    response_model=PlaceAdminResponse,
    summary="Aprovar, rejeitar ou editar local",
)
def admin_update_place(
    place_id: int,
    place_in: PlaceUpdate,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
):
    place = _get_or_404(db, Place, place_id, "Local")
    _apply_updates(place, place_in)
    place.reviewed_by_id = current_admin.id
    db.commit()
    db.refresh(place)
    return PlaceAdminResponse.model_validate(place)


@router.delete(
    "/places/{place_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir local",
)
def admin_delete_place(place_id: int, db: Session = Depends(get_db)):
    place = _get_or_404(db, Place, place_id, "Local")
    db.delete(place)
    db.commit()
    return None


# -----------------------------------------------------------------------------
# 4. PLANTÕES E AVISOS DA CIDADE
# -----------------------------------------------------------------------------
@router.get(
    "/notices",
    response_model=list[CityNoticeResponse],
    summary="Listar todos os avisos e plantões",
)
def admin_list_notices(db: Session = Depends(get_db)):
    notices = db.query(CityNotice).order_by(CityNotice.created_at.desc()).all()
    return [CityNoticeResponse.model_validate(n) for n in notices]


@router.post(
    "/notices",
    response_model=CityNoticeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Criar novo aviso ou plantão",
)
def admin_create_notice(
    notice_in: CityNoticeCreate,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
):
    new_notice = CityNotice(
        title=notice_in.title.strip(),
        message=notice_in.message.strip(),
        priority=notice_in.priority,
        category=notice_in.category.strip() if notice_in.category else None,
        valid_until=notice_in.valid_until,
        is_active=notice_in.is_active,
        created_by_id=current_admin.id,
    )
    db.add(new_notice)
    db.commit()
    db.refresh(new_notice)
    return CityNoticeResponse.model_validate(new_notice)


@router.patch(
    "/notices/{notice_id}",
    response_model=CityNoticeResponse,
    summary="Atualizar aviso ou plantão",
)
def admin_update_notice(
    notice_id: int,
    notice_in: CityNoticeUpdate,
    db: Session = Depends(get_db),
):
    notice = _get_or_404(db, CityNotice, notice_id, "Aviso")
    _apply_updates(notice, notice_in)
    db.commit()
    db.refresh(notice)
    return CityNoticeResponse.model_validate(notice)


@router.delete(
    "/notices/{notice_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir aviso ou plantão",
)
def admin_delete_notice(notice_id: int, db: Session = Depends(get_db)):
    notice = _get_or_404(db, CityNotice, notice_id, "Aviso")
    db.delete(notice)
    db.commit()
    return None


# -----------------------------------------------------------------------------
# 5. ÚLTIMAS DA CIDADE (AGORA LAGUNA)
# -----------------------------------------------------------------------------
@router.get(
    "/news",
    response_model=list[NewsHighlightResponse],
    summary="Listar manchetes de notícias",
)
def admin_list_news(db: Session = Depends(get_db)):
    items = db.query(NewsHighlight).all()
    items.sort(
        key=lambda item: normalize_datetime(item.published_at or item.created_at).timestamp(),
        reverse=True,
    )
    return [NewsHighlightResponse.model_validate(item) for item in items]


@router.post(
    "/news",
    response_model=NewsHighlightResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar destaque de notícia",
)
def admin_create_news(
    news_in: NewsHighlightCreate,
    db: Session = Depends(get_db),
):
    new_news = NewsHighlight(
        title=news_in.title.strip(),
        summary=news_in.summary,
        source_name=news_in.source_name.strip(),
        source_url=news_in.source_url.strip(),
        image_url=news_in.image_url,
        published_at=news_in.published_at or datetime.now(timezone.utc),
        is_active=news_in.is_active,
    )
    db.add(new_news)
    db.commit()
    db.refresh(new_news)
    return NewsHighlightResponse.model_validate(new_news)


@router.patch(
    "/news/{news_id}",
    response_model=NewsHighlightResponse,
    summary="Editar destaque de notícia",
)
def admin_update_news(
    news_id: int,
    news_in: NewsHighlightUpdate,
    db: Session = Depends(get_db),
):
    news_item = _get_or_404(db, NewsHighlight, news_id, "Destaque de notícia")
    _apply_updates(news_item, news_in)
    db.commit()
    db.refresh(news_item)
    return NewsHighlightResponse.model_validate(news_item)


@router.delete(
    "/news/{news_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir destaque de notícia",
)
def admin_delete_news(news_id: int, db: Session = Depends(get_db)):
    news_item = _get_or_404(db, NewsHighlight, news_id, "Destaque de notícia")
    db.delete(news_item)
    db.commit()
    return None


# -----------------------------------------------------------------------------
# 6. CONFIGURAÇÕES DA CIDADE (TARIFAS DA BALSA E PRAIAS)
# -----------------------------------------------------------------------------
@router.post(
    "/ferry/tariffs",
    response_model=FerryTariffResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Criar nova tarifa da balsa",
)
def admin_create_ferry_tariff(
    tariff_in: FerryTariffCreate,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
):
    new_tariff = FerryTariff(
        category=tariff_in.category.strip(),
        description=tariff_in.description,
        price=tariff_in.price,
        return_included=tariff_in.return_included,
        is_active=tariff_in.is_active,
        display_order=tariff_in.display_order,
        updated_by_id=current_admin.id,
    )
    db.add(new_tariff)
    db.commit()
    db.refresh(new_tariff)
    return FerryTariffResponse.model_validate(new_tariff)


@router.patch(
    "/ferry/tariffs/{tariff_id}",
    response_model=FerryTariffResponse,
    summary="Editar tarifa da balsa",
)
def admin_update_ferry_tariff(
    tariff_id: int,
    tariff_in: FerryTariffUpdate,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
):
    tariff = _get_or_404(db, FerryTariff, tariff_id, "Tarifa da balsa")
    _apply_updates(tariff, tariff_in)
    tariff.updated_by_id = current_admin.id
    db.commit()
    db.refresh(tariff)
    return FerryTariffResponse.model_validate(tariff)


@router.delete(
    "/ferry/tariffs/{tariff_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir tarifa da balsa",
)
def admin_delete_ferry_tariff(tariff_id: int, db: Session = Depends(get_db)):
    tariff = _get_or_404(db, FerryTariff, tariff_id, "Tarifa da balsa")
    db.delete(tariff)
    db.commit()
    return None


@router.post(
    "/beaches",
    response_model=BeachResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar nova praia",
)
def admin_create_beach(
    beach_in: BeachCreate,
    db: Session = Depends(get_db),
):
    clean_name = beach_in.name.strip()
    if not clean_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Informe o nome da praia.",
        )

    existing = (
        db.query(Beach)
        .filter(func.lower(Beach.name) == clean_name.lower())
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Já existe uma praia cadastrada com o nome '{clean_name}'.",
        )

    new_beach = Beach(
        name=clean_name,
        description=beach_in.description.strip() if beach_in.description else None,
        sea_profile=beach_in.sea_profile.strip() if beach_in.sea_profile else None,
        sheltered_winds=beach_in.sheltered_winds.strip() if beach_in.sheltered_winds else None,
        best_swell_direction=(
            beach_in.best_swell_direction.strip() if beach_in.best_swell_direction else None
        ),
        has_lifeguard=beach_in.has_lifeguard,
        has_kiosks=beach_in.has_kiosks,
        image_url=beach_in.image_url.strip() if beach_in.image_url else None,
        display_order=beach_in.display_order,
    )
    db.add(new_beach)
    db.commit()
    db.refresh(new_beach)
    return BeachResponse.model_validate(new_beach)


@router.patch(
    "/beaches/{beach_id}",
    response_model=BeachResponse,
    summary="Editar informações e perfil de vento da praia",
)
def admin_update_beach(
    beach_id: int,
    beach_in: BeachUpdate,
    db: Session = Depends(get_db),
):
    beach = _get_or_404(db, Beach, beach_id, "Praia")
    _apply_updates(beach, beach_in)
    db.commit()
    db.refresh(beach)
    return BeachResponse.model_validate(beach)


@router.delete(
    "/beaches/{beach_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir praia",
)
def admin_delete_beach(beach_id: int, db: Session = Depends(get_db)):
    beach = _get_or_404(db, Beach, beach_id, "Praia")
    db.delete(beach)
    db.commit()
    return None


# -----------------------------------------------------------------------------
# 7. TRECHOS MONITORADOS (BALSA E TRÂNSITO URBANO)
# -----------------------------------------------------------------------------
@router.get(
    "/routes",
    response_model=list[MonitoredRouteResponse],
    summary="Listar trechos monitorados",
)
def admin_list_routes(db: Session = Depends(get_db)):
    routes = (
        db.query(MonitoredRoute)
        .order_by(MonitoredRoute.display_order, MonitoredRoute.id)
        .all()
    )
    return [MonitoredRouteResponse.model_validate(r) for r in routes]


@router.post(
    "/routes",
    response_model=MonitoredRouteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Criar novo trecho monitorado",
)
def admin_create_route(
    route_in: MonitoredRouteCreate,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
):
    clean_name = route_in.name.strip()
    if not clean_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Informe o nome do trecho.",
        )

    new_route = MonitoredRoute(
        name=clean_name,
        subtitle=route_in.subtitle.strip() if route_in.subtitle else None,
        category=(route_in.category or "balsa").strip().lower(),
        display_order=route_in.display_order,
        is_active=route_in.is_active,
        created_by_id=current_admin.id,
    )
    db.add(new_route)
    db.commit()
    db.refresh(new_route)
    return MonitoredRouteResponse.model_validate(new_route)


@router.patch(
    "/routes/{route_id}",
    response_model=MonitoredRouteResponse,
    summary="Atualizar trecho monitorado",
)
def admin_update_route(
    route_id: int,
    route_in: MonitoredRouteUpdate,
    db: Session = Depends(get_db),
):
    route = _get_or_404(db, MonitoredRoute, route_id, "Trecho monitorado")
    _apply_updates(route, route_in)
    db.commit()
    db.refresh(route)
    return MonitoredRouteResponse.model_validate(route)


@router.delete(
    "/routes/{route_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir trecho monitorado",
)
def admin_delete_route(route_id: int, db: Session = Depends(get_db)):
    route = _get_or_404(db, MonitoredRoute, route_id, "Trecho monitorado")
    db.delete(route)
    db.commit()
    return None
