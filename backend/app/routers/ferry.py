import time
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.utils import normalize_datetime
from app.models import FerryReport, FerryTariff, MonitoredRoute, RouteReport
from app.schemas import (
    FerryReportCreate,
    FerryReportResponse,
    FerryStatusSummary,
    FerryTariffResponse,
    MonitoredRouteStatus,
)

router = APIRouter(prefix="/ferry", tags=["Ferry"])

# Cache simples em memória para rate-limit por IP + trecho (route_id ou sentido legado)
RATE_LIMIT_CACHE: dict[str, float] = {}
RATE_LIMIT_SECONDS = 60

STATUS_META = {
    "free": (
        "Livre",
        "Fluxo livre, sem retenção no momento",
    ),
    "moderate": (
        "Moderada",
        "Movimento moderado, pequena retenção",
    ),
    "heavy": (
        "Longa",
        "Fila longa e trânsito lento no trecho",
    ),
    "unknown": (
        "Sem relatos",
        "Sem relatos nas últimas 2 horas. Fluxo estimado como normal.",
    ),
}

LEGACY_STATUS_MAP = {
    "normal": "free",
    "livre": "free",
    "free": "free",
    "fila_moderada": "moderate",
    "moderada": "moderate",
    "moderate": "moderate",
    "fila_intensa": "heavy",
    "longa": "heavy",
    "heavy": "heavy",
}


def _compute_overall_summary(
    route_statuses: list[MonitoredRouteStatus],
) -> tuple[str, str, int, int]:
    """Calcula a Situação Geral dinâmica com base nos trechos monitorados."""
    heavy_count = sum(1 for item in route_statuses if item.status == "heavy")
    moderate_count = sum(1 for item in route_statuses if item.status == "moderate")
    reported_count = sum(1 for item in route_statuses if item.status != "unknown")

    if heavy_count >= 2 and reported_count >= 2 and heavy_count == reported_count:
        return (
            "red",
            "Alerta Geral: Fila Intensa em Todos os Trechos",
            heavy_count,
            moderate_count,
        )
    if heavy_count >= 2:
        return (
            "red",
            f"Alerta: Fila Intensa em {heavy_count} Trechos",
            heavy_count,
            moderate_count,
        )
    if heavy_count == 1:
        return (
            "red",
            "Atenção: Fila Intensa em 1 Trecho",
            heavy_count,
            moderate_count,
        )
    if moderate_count >= 1:
        suffix = "Trecho" if moderate_count == 1 else "Trechos"
        return (
            "amber",
            f"Movimento Moderado em {moderate_count} {suffix}",
            heavy_count,
            moderate_count,
        )
    return (
        "green",
        "Trânsito e Travessia Fluindo Normalmente",
        heavy_count,
        moderate_count,
    )


@router.get(
    "/tariffs",
    response_model=list[FerryTariffResponse],
    summary="Tarifas da Balsa de Laguna",
    description="Retorna a lista de tarifas vigentes da travessia da Barra/Magalhães ordenada por exibição.",
)
def get_ferry_tariffs(db: Session = Depends(get_db)):
    tariffs = (
        db.query(FerryTariff)
        .filter(FerryTariff.is_active == True)  # noqa: E712
        .order_by(FerryTariff.display_order)
        .all()
    )
    return [FerryTariffResponse.model_validate(t) for t in tariffs]


@router.get(
    "/status",
    response_model=FerryStatusSummary,
    summary="Status em tempo real da Balsa e Trechos Monitorados",
    description="Retorna todos os trechos ativos de trânsito/travessia com status predominante das últimas 2 horas e Situação Geral.",
)
def get_ferry_status(db: Session = Depends(get_db)):
    now_utc = datetime.now(timezone.utc)
    cutoff_2h = now_utc - timedelta(hours=2)

    active_routes = (
        db.query(MonitoredRoute)
        .filter(MonitoredRoute.is_active == True)  # noqa: E712
        .order_by(MonitoredRoute.display_order, MonitoredRoute.id)
        .all()
    )

    recent_reports = (
        db.query(RouteReport)
        .order_by(RouteReport.reported_at.desc())
        .limit(300)
        .all()
    )

    reports_by_route: dict[int, list[RouteReport]] = {}
    for rep in recent_reports:
        rep_time = normalize_datetime(rep.reported_at)
        if rep_time >= cutoff_2h:
            reports_by_route.setdefault(rep.route_id, []).append(rep)

    route_statuses: list[MonitoredRouteStatus] = []
    for route in active_routes:
        route_reps = reports_by_route.get(route.id, [])
        if not route_reps:
            label, message = STATUS_META["unknown"]
            route_statuses.append(
                MonitoredRouteStatus(
                    route_id=route.id,
                    name=route.name,
                    subtitle=route.subtitle,
                    category=route.category,
                    status="unknown",
                    status_label=label,
                    status_message=message,
                    total_reports_last_2h=0,
                    latest_report_time=None,
                    minutes_since_last_report=None,
                    latest_comment=None,
                )
            )
            continue

        latest = route_reps[0]
        latest_time = normalize_datetime(latest.reported_at)
        minutes_since = max(0, int((now_utc - latest_time).total_seconds() // 60))

        # Status predominante nas últimas 2h (empate favorece o relato mais recente)
        counts = Counter(r.queue_status for r in route_reps)
        max_count = max(counts.values())
        predominant = next(
            (r.queue_status for r in route_reps if counts[r.queue_status] == max_count),
            latest.queue_status,
        )

        label, message = STATUS_META.get(predominant, STATUS_META["unknown"])
        route_statuses.append(
            MonitoredRouteStatus(
                route_id=route.id,
                name=route.name,
                subtitle=route.subtitle,
                category=route.category,
                status=predominant,  # type: ignore[arg-type]
                status_label=label,
                status_message=message,
                total_reports_last_2h=len(route_reps),
                latest_report_time=latest_time,
                minutes_since_last_report=minutes_since,
                latest_comment=latest.comment,
            )
        )

    overall_status, overall_label, heavy_count, moderate_count = _compute_overall_summary(
        route_statuses
    )

    return FerryStatusSummary(
        updated_at=now_utc,
        overall_status=overall_status,  # type: ignore[arg-type]
        overall_label=overall_label,
        heavy_count=heavy_count,
        moderate_count=moderate_count,
        routes=route_statuses,
    )


@router.post(
    "/reports",
    response_model=FerryReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Enviar relato de fila/trânsito de um trecho",
    description="Registra um relato colaborativo por route_id (ou formato legado) protegido por rate-limit por IP.",
)
def create_ferry_report(
    report_in: FerryReportCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else "unknown"
    now_ts = time.time()

    # Fluxo principal: relato em trecho monitorado (route_id)
    if report_in.route_id is not None:
        route = (
            db.query(MonitoredRoute)
            .filter(MonitoredRoute.id == report_in.route_id)
            .first()
        )
        if not route:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trecho monitorado não encontrado.",
            )
        if not route.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Este trecho está temporariamente desativado.",
            )

        resolved_queue_status = report_in.queue_status
        if not resolved_queue_status and report_in.status:
            resolved_queue_status = LEGACY_STATUS_MAP.get(report_in.status.strip().lower())  # type: ignore[assignment]

        if resolved_queue_status not in ("free", "moderate", "heavy"):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Informe um queue_status válido: 'free', 'moderate' ou 'heavy'.",
            )

        rate_key = f"{client_ip}:route:{route.id}"
        last_reported = RATE_LIMIT_CACHE.get(rate_key)
        if last_reported and (now_ts - last_reported) < RATE_LIMIT_SECONDS:
            remaining_seconds = max(1, int(RATE_LIMIT_SECONDS - (now_ts - last_reported)))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Você já enviou um relato para '{route.name}' recentemente. "
                    f"Aguarde {remaining_seconds} segundos para enviar outro."
                ),
            )

        RATE_LIMIT_CACHE[rate_key] = now_ts

        comment_text = report_in.comment or report_in.notes
        new_route_report = RouteReport(
            route_id=route.id,
            queue_status=resolved_queue_status,
            comment=comment_text.strip() if comment_text else None,
        )
        db.add(new_route_report)
        db.commit()
        db.refresh(new_route_report)

        return FerryReportResponse(
            id=new_route_report.id,
            route_id=new_route_report.route_id,
            queue_status=new_route_report.queue_status,  # type: ignore[arg-type]
            comment=new_route_report.comment,
            reported_at=new_route_report.reported_at,
        )

    # Fluxo legado por compatibilidade (direction + status)
    if not report_in.status:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Informe 'route_id' e 'queue_status'.",
        )

    direction = report_in.direction or "center_to_barra"
    rate_key = f"{client_ip}:{direction}"
    last_reported = RATE_LIMIT_CACHE.get(rate_key)

    if last_reported and (now_ts - last_reported) < RATE_LIMIT_SECONDS:
        remaining_seconds = max(1, int(RATE_LIMIT_SECONDS - (now_ts - last_reported)))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Você já enviou um relato para este sentido recentemente. "
                f"Aguarde {remaining_seconds} segundos para enviar outro."
            ),
        )

    RATE_LIMIT_CACHE[rate_key] = now_ts

    new_report = FerryReport(
        direction=direction,
        status=report_in.status,
        wait_time_minutes=report_in.wait_time_minutes,
        notes=report_in.notes,
        source=report_in.source,
    )
    db.add(new_report)
    db.commit()
    db.refresh(new_report)

    return FerryReportResponse.model_validate(new_report)
