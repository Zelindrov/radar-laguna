from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

# -----------------------------------------------------------------------------
# Tipos Literais Compartilhados
# -----------------------------------------------------------------------------
AdminRole = Literal["owner", "partner_editor"]
EventStatus = Literal["pending", "approved", "rejected"]
PlaceStatus = Literal["pending", "approved", "rejected"]
FerryDirection = Literal["center_to_barra", "barra_to_center"]
FerryReportSource = Literal["official", "community", "admin"]
NoticePriority = Literal["low", "normal", "high", "urgent"]
BeachConditionRating = Literal["Ideal hoje", "Moderada", "Vento direto"]
RouteQueueStatus = Literal["free", "moderate", "heavy"]
RoutePredominantStatus = Literal["free", "moderate", "heavy", "unknown"]
OverallTrafficStatus = Literal["green", "amber", "red"]


# -----------------------------------------------------------------------------
# 1. ADMIN & AUTH SCHEMAS
# -----------------------------------------------------------------------------
class AdminBase(BaseModel):
    name: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255, description="E-mail único do administrador")
    role: AdminRole = "partner_editor"


class AdminCreate(AdminBase):
    password: str = Field(..., min_length=8, description="Senha forte para acesso ao painel")


class AdminUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=100)
    email: Optional[str] = Field(default=None, max_length=255)
    role: Optional[AdminRole] = None
    is_active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=8)


class AdminPublic(AdminBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    # Regra de privacidade: password_hash NUNCA é exposto neste schema


class LoginRequest(BaseModel):
    email: str = Field(..., description="E-mail cadastrado do administrador")
    password: str = Field(..., description="Senha de acesso")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    admin: AdminPublic


# -----------------------------------------------------------------------------
# 2. EVENT SCHEMAS
# -----------------------------------------------------------------------------
class EventBase(BaseModel):
    title: str = Field(..., max_length=200)
    description: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=50)
    location_name: str = Field(..., max_length=200)
    address: Optional[str] = Field(default=None, max_length=255)
    start_date: datetime
    end_date: Optional[datetime] = None
    ticket_info: Optional[str] = Field(default=None, max_length=100)
    image_url: Optional[str] = Field(default=None, max_length=500)
    source_url: Optional[str] = Field(default=None, max_length=500)


class EventCreate(EventBase):
    submitter_name: Optional[str] = Field(default=None, max_length=100)
    submitter_contact: Optional[str] = Field(
        default=None, max_length=150, description="Telefone/e-mail para moderação interna"
    )


class EventUpdate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=50)
    location_name: Optional[str] = Field(default=None, max_length=200)
    address: Optional[str] = Field(default=None, max_length=255)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    ticket_info: Optional[str] = Field(default=None, max_length=100)
    image_url: Optional[str] = Field(default=None, max_length=500)
    source_url: Optional[str] = Field(default=None, max_length=500)
    status: Optional[EventStatus] = None
    submitter_name: Optional[str] = Field(default=None, max_length=100)
    review_notes: Optional[str] = None


class EventPublic(EventBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: EventStatus
    submitter_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    # Regra de privacidade: submitter_contact NUNCA é exposto neste schema


class EventAdminResponse(EventPublic):
    submitter_contact: Optional[str] = None
    reviewed_by_id: Optional[int] = None
    review_notes: Optional[str] = None


# -----------------------------------------------------------------------------
# 3. PLACE SCHEMAS (GUIA LOCAL)
# -----------------------------------------------------------------------------
class PlaceBase(BaseModel):
    name: str = Field(..., max_length=200)
    category: str = Field(..., max_length=50)
    description: Optional[str] = None
    neighborhood: str = Field(..., max_length=100)
    address: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)
    instagram: Optional[str] = Field(default=None, max_length=100)
    website_url: Optional[str] = Field(default=None, max_length=500)
    image_url: Optional[str] = Field(default=None, max_length=500)


class PlaceCreate(PlaceBase):
    submitter_name: Optional[str] = Field(default=None, max_length=100)
    submitter_contact: Optional[str] = Field(
        default=None, max_length=150, description="Contato mantido privado para checagem"
    )


class PlaceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=200)
    category: Optional[str] = Field(default=None, max_length=50)
    description: Optional[str] = None
    neighborhood: Optional[str] = Field(default=None, max_length=100)
    address: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)
    instagram: Optional[str] = Field(default=None, max_length=100)
    website_url: Optional[str] = Field(default=None, max_length=500)
    image_url: Optional[str] = Field(default=None, max_length=500)
    status: Optional[PlaceStatus] = None


class PlacePublic(PlaceBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    likes_count: int
    status: PlaceStatus
    submitter_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    # Regra de privacidade: submitter_contact NUNCA é exposto neste schema


class PlaceAdminResponse(PlacePublic):
    submitter_contact: Optional[str] = None
    reviewed_by_id: Optional[int] = None


# -----------------------------------------------------------------------------
# 4. FERRY TARIFF SCHEMAS
# -----------------------------------------------------------------------------
class FerryTariffBase(BaseModel):
    category: str = Field(..., max_length=100)
    description: Optional[str] = Field(default=None, max_length=255)
    price: Decimal = Field(..., ge=0, decimal_places=2)
    return_included: bool = False
    is_active: bool = True
    display_order: int = 0


class FerryTariffCreate(FerryTariffBase):
    pass


class FerryTariffUpdate(BaseModel):
    category: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = Field(default=None, max_length=255)
    price: Optional[Decimal] = Field(default=None, ge=0, decimal_places=2)
    return_included: Optional[bool] = None
    is_active: Optional[bool] = None
    display_order: Optional[int] = None


class FerryTariffResponse(FerryTariffBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    updated_by_id: Optional[int] = None
    updated_at: datetime


# -----------------------------------------------------------------------------
# 5. FERRY REPORT, MONITORED ROUTES & STATUS SUMMARY SCHEMAS
# -----------------------------------------------------------------------------
class MonitoredRouteBase(BaseModel):
    name: str = Field(..., max_length=120)
    subtitle: Optional[str] = Field(default=None, max_length=180)
    category: str = Field(default="balsa", max_length=50)
    display_order: int = 0
    is_active: bool = True


class MonitoredRouteCreate(MonitoredRouteBase):
    pass


class MonitoredRouteUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=120)
    subtitle: Optional[str] = Field(default=None, max_length=180)
    category: Optional[str] = Field(default=None, max_length=50)
    display_order: Optional[int] = None
    is_active: Optional[bool] = None


class MonitoredRouteResponse(MonitoredRouteBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_by_id: Optional[int] = None
    created_at: datetime


class RouteReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    route_id: int
    queue_status: RouteQueueStatus
    comment: Optional[str] = None
    reported_at: datetime


class FerryReportBase(BaseModel):
    direction: FerryDirection = Field(
        default="center_to_barra",
        description="Sentido da travessia (legado): center_to_barra ou barra_to_center",
    )
    status: str = Field(
        ...,
        max_length=50,
        description="Situação relatada: normal, fila_moderada, fila_intensa, etc.",
    )
    wait_time_minutes: Optional[int] = Field(
        default=None, ge=0, description="Tempo estimado de espera em minutos"
    )
    notes: Optional[str] = Field(default=None, description="Observações complementares")
    source: FerryReportSource = "community"


class FerryReportCreate(BaseModel):
    # Novo formato para trechos dinâmicos
    route_id: Optional[int] = None
    queue_status: Optional[RouteQueueStatus] = None
    comment: Optional[str] = Field(default=None, max_length=500)
    # Formato legado mantido por compatibilidade
    direction: Optional[FerryDirection] = None
    status: Optional[str] = Field(default=None, max_length=50)
    wait_time_minutes: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = None
    source: FerryReportSource = "community"


class FerryReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    route_id: Optional[int] = None
    queue_status: Optional[RouteQueueStatus] = None
    comment: Optional[str] = None
    reported_at: Optional[datetime] = None
    direction: Optional[FerryDirection] = None
    status: Optional[str] = None
    wait_time_minutes: Optional[int] = None
    notes: Optional[str] = None
    source: Optional[FerryReportSource] = None
    reported_by_id: Optional[int] = None
    created_at: Optional[datetime] = None


class MonitoredRouteStatus(BaseModel):
    route_id: int
    name: str
    subtitle: Optional[str] = None
    category: str
    status: RoutePredominantStatus
    status_label: str
    status_message: str
    total_reports_last_2h: int = 0
    latest_report_time: Optional[datetime] = None
    minutes_since_last_report: Optional[int] = None
    latest_comment: Optional[str] = None


class FerryDirectionStatus(BaseModel):
    direction: FerryDirection
    direction_label: str
    status: str
    average_wait_time_minutes: Optional[int] = None
    total_reports_last_2h: int = 0
    latest_report_time: Optional[datetime] = None
    latest_notes: Optional[str] = None


class FerryStatusSummary(BaseModel):
    updated_at: datetime
    overall_status: OverallTrafficStatus
    overall_label: str
    heavy_count: int = 0
    moderate_count: int = 0
    routes: list[MonitoredRouteStatus] = []


# -----------------------------------------------------------------------------
# 6. BEACH & WEATHER SCHEMAS
# -----------------------------------------------------------------------------
class BeachBase(BaseModel):
    name: str = Field(..., max_length=100)
    description: Optional[str] = None
    sea_profile: Optional[str] = Field(default=None, max_length=150)
    sheltered_winds: Optional[str] = Field(default=None, max_length=150)
    best_swell_direction: Optional[str] = Field(default=None, max_length=100)
    has_lifeguard: bool = True
    has_kiosks: bool = True
    image_url: Optional[str] = Field(default=None, max_length=500)
    display_order: int = 0


class BeachCreate(BeachBase):
    pass


class BeachUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = None
    sea_profile: Optional[str] = Field(default=None, max_length=150)
    sheltered_winds: Optional[str] = Field(default=None, max_length=150)
    best_swell_direction: Optional[str] = Field(default=None, max_length=100)
    has_lifeguard: Optional[bool] = None
    has_kiosks: Optional[bool] = None
    image_url: Optional[str] = Field(default=None, max_length=500)
    display_order: Optional[int] = None


class BeachResponse(BeachBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class BeachRecommendation(BaseModel):
    beach: BeachResponse
    condition: BeachConditionRating
    sheltered_winds: Optional[str] = None
    recommendation_reason: str


class WeatherConditions(BaseModel):
    temperature_celsius: Optional[float] = None
    wind_speed_kmh: Optional[float] = None
    wind_direction_degrees: Optional[float] = None
    wind_direction_cardinal: Optional[str] = None
    weather_code: Optional[int] = None
    weather_description: Optional[str] = None


class MarineConditions(BaseModel):
    wave_height_meters: Optional[float] = None
    wave_period_seconds: Optional[float] = None
    wave_direction_degrees: Optional[float] = None
    wave_direction_cardinal: Optional[str] = None


class WeatherDashboardResponse(BaseModel):
    timestamp: datetime
    location: str = "Laguna, SC"
    weather: WeatherConditions
    marine: MarineConditions
    beach_recommendations: list[BeachRecommendation]


# -----------------------------------------------------------------------------
# 7. CITY NOTICE SCHEMAS
# -----------------------------------------------------------------------------
class CityNoticeBase(BaseModel):
    title: str = Field(..., max_length=200)
    message: str
    priority: NoticePriority = "normal"
    category: Optional[str] = Field(default=None, max_length=50)
    valid_until: Optional[datetime] = None
    is_active: bool = True


class CityNoticeCreate(CityNoticeBase):
    pass


class CityNoticeUpdate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    message: Optional[str] = None
    priority: Optional[NoticePriority] = None
    category: Optional[str] = Field(default=None, max_length=50)
    valid_until: Optional[datetime] = None
    is_active: Optional[bool] = None


class CityNoticeResponse(CityNoticeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_by_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime


# -----------------------------------------------------------------------------
# 8. NEWS HIGHLIGHT SCHEMAS
# -----------------------------------------------------------------------------
class NewsHighlightBase(BaseModel):
    title: str = Field(..., max_length=250)
    summary: Optional[str] = None
    source_name: str = Field(default="Agora Laguna", max_length=100)
    source_url: str = Field(..., max_length=500)
    image_url: Optional[str] = Field(default=None, max_length=500)
    published_at: Optional[datetime] = None
    is_active: bool = True


class NewsHighlightCreate(NewsHighlightBase):
    pass


class NewsHighlightUpdate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=250)
    summary: Optional[str] = None
    source_name: Optional[str] = Field(default=None, max_length=100)
    source_url: Optional[str] = Field(default=None, max_length=500)
    image_url: Optional[str] = Field(default=None, max_length=500)
    published_at: Optional[datetime] = None
    is_active: Optional[bool] = None


class NewsHighlightResponse(NewsHighlightBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


# -----------------------------------------------------------------------------
# 9. ADMIN DASHBOARD SUMMARY
# -----------------------------------------------------------------------------
class AdminSummary(BaseModel):
    pending_events: int
    pending_places: int
    active_notices: int
    featured_news: int


# -----------------------------------------------------------------------------
# 10. ANALYTICS SCHEMAS
# -----------------------------------------------------------------------------
class AnalyticsPingRequest(BaseModel):
    visitor_id: str = Field(..., min_length=1, max_length=100)
    path: str = Field(default="/", max_length=255)


class AnalyticsPingResponse(BaseModel):
    recorded: bool
    online_updated: bool


class DailyViewsPoint(BaseModel):
    date: str
    views: int


class MonthlyViewsPoint(BaseModel):
    month: str
    views: int


class HourlyViewsPoint(BaseModel):
    hour: str
    views: int


class AnalyticsDashboardResponse(BaseModel):
    online_now: int
    today_views: int
    today_unique: int
    month_views: int
    month_unique: int
    year_views: int
    year_unique: int
    daily_series: list[DailyViewsPoint]
    monthly_series: list[MonthlyViewsPoint]
    hourly_distribution: list[HourlyViewsPoint]
    peak_hour_label: str
