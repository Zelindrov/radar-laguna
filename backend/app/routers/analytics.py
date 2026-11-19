from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_admin
from app.core.utils import normalize_datetime
from app.models import Admin, SiteVisit
from app.schemas import (
    AnalyticsDashboardResponse,
    AnalyticsPingRequest,
    AnalyticsPingResponse,
    DailyViewsPoint,
    HourlyViewsPoint,
    MonthlyViewsPoint,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])

# Fuso horário de Brasília / Santa Catarina (UTC-3)
BRT_TZ = timezone(timedelta(hours=-3))

MONTH_LABELS = [
    "Jan",
    "Fev",
    "Mar",
    "Abr",
    "Mai",
    "Jun",
    "Jul",
    "Ago",
    "Set",
    "Out",
    "Nov",
    "Dez",
]

# Registro em memória para presença imediata em tempo real (complementa site_visits)
ONLINE_VISITORS: dict[str, datetime] = {}


def _to_brt(dt: datetime) -> datetime:
    """Converte datetime naive/aware em UTC para o fuso de Brasília/SC (UTC-3)."""
    return normalize_datetime(dt).astimezone(BRT_TZ)


def _prune_online_visitors(now_utc: datetime) -> None:
    """Remove visitantes inativos há mais de 5 minutos do cache em memória."""
    cutoff = now_utc - timedelta(minutes=5)
    expired = [vid for vid, seen_at in ONLINE_VISITORS.items() if seen_at < cutoff]
    for vid in expired:
        ONLINE_VISITORS.pop(vid, None)


@router.post(
    "/ping",
    response_model=AnalyticsPingResponse,
    summary="Registrar ping de visita pública",
    description="Registra acesso anônimo ao portal público (ignora rotas admin e deduplica por 60s por visitante).",
)
def ping_analytics(payload: AnalyticsPingRequest, db: Session = Depends(get_db)):
    clean_visitor = payload.visitor_id.strip()
    clean_path = (payload.path or "/").strip() or "/"

    if "admin" in clean_path.lower():
        return AnalyticsPingResponse(recorded=False, online_updated=False)

    now_utc = datetime.now(timezone.utc)
    _prune_online_visitors(now_utc)
    ONLINE_VISITORS[clean_visitor] = now_utc

    last_visit = (
        db.query(SiteVisit)
        .filter(SiteVisit.visitor_id == clean_visitor)
        .order_by(SiteVisit.visited_at.desc())
        .first()
    )

    if last_visit is not None:
        elapsed = (now_utc - normalize_datetime(last_visit.visited_at)).total_seconds()
        if elapsed < 60:
            return AnalyticsPingResponse(recorded=False, online_updated=True)

    visit = SiteVisit(
        visitor_id=clean_visitor,
        path=clean_path[:255],
        visited_at=now_utc,
    )
    db.add(visit)
    db.commit()
    return AnalyticsPingResponse(recorded=True, online_updated=True)


@router.get(
    "/dashboard",
    response_model=AnalyticsDashboardResponse,
    summary="Métricas e relatórios de audiência (Admin)",
    description="Retorna usuários online, totais hoje/mês/ano (UTC-3) e séries para gráficos.",
)
def get_analytics_dashboard(
    db: Session = Depends(get_db),
    _: Admin = Depends(get_current_admin),
):
    now_utc = datetime.now(timezone.utc)
    now_brt = now_utc.astimezone(BRT_TZ)
    today_brt = now_brt.date()
    cutoff_online_utc = now_utc - timedelta(minutes=5)

    _prune_online_visitors(now_utc)

    cutoff_14d_date: date = today_brt - timedelta(days=13)
    start_of_year_brt = datetime(now_brt.year, 1, 1, 0, 0, 0, tzinfo=BRT_TZ)
    start_14d_brt = datetime.combine(cutoff_14d_date, time.min, tzinfo=BRT_TZ)
    # Margem de 1 dia para evitar divergência com datetimes naive em SQLite
    query_since_utc = (min(start_of_year_brt, start_14d_brt) - timedelta(days=1)).astimezone(
        timezone.utc
    )

    visits = (
        db.query(SiteVisit)
        .filter(SiteVisit.visited_at >= query_since_utc.replace(tzinfo=None))
        .all()
    )

    online_visitors_set: set[str] = set(ONLINE_VISITORS.keys())
    today_views = 0
    today_unique_set: set[str] = set()
    month_views = 0
    month_unique_set: set[str] = set()
    year_views = 0
    year_unique_set: set[str] = set()

    daily_counts: dict[date, int] = {
        cutoff_14d_date + timedelta(days=offset): 0 for offset in range(14)
    }
    monthly_counts: dict[int, int] = {m: 0 for m in range(1, 13)}
    hourly_counts: dict[int, int] = {h: 0 for h in range(24)}

    for visit in visits:
        v_utc = normalize_datetime(visit.visited_at)
        if v_utc >= cutoff_online_utc:
            online_visitors_set.add(visit.visitor_id)

        v_brt = _to_brt(v_utc)
        v_date = v_brt.date()

        if v_date == today_brt:
            today_views += 1
            today_unique_set.add(visit.visitor_id)

        if v_brt.year == now_brt.year and v_brt.month == now_brt.month:
            month_views += 1
            month_unique_set.add(visit.visitor_id)

        if v_brt.year == now_brt.year:
            year_views += 1
            year_unique_set.add(visit.visitor_id)
            monthly_counts[v_brt.month] += 1
            hourly_counts[v_brt.hour] += 1

        if v_date in daily_counts:
            daily_counts[v_date] += 1

    daily_series = [
        DailyViewsPoint(date=day.strftime("%d/%m"), views=daily_counts[day])
        for day in sorted(daily_counts.keys())
    ]

    monthly_series = [
        MonthlyViewsPoint(month=MONTH_LABELS[m - 1], views=monthly_counts[m])
        for m in range(1, 13)
    ]

    hourly_distribution = [
        HourlyViewsPoint(hour=f"{h:02d}h", views=hourly_counts[h]) for h in range(24)
    ]

    total_hourly = sum(hourly_counts.values())
    if total_hourly == 0:
        peak_hour_label = "Sem dados suficientes"
    else:
        peak_hour = max(range(24), key=lambda h: hourly_counts[h])
        next_hour = (peak_hour + 1) % 24
        peak_hour_label = f"{peak_hour:02d}h às {next_hour:02d}h"

    return AnalyticsDashboardResponse(
        online_now=len(online_visitors_set),
        today_views=today_views,
        today_unique=len(today_unique_set),
        month_views=month_views,
        month_unique=len(month_unique_set),
        year_views=year_views,
        year_unique=len(year_unique_set),
        daily_series=daily_series,
        monthly_series=monthly_series,
        hourly_distribution=hourly_distribution,
        peak_hour_label=peak_hour_label,
    )
