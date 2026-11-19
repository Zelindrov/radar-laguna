from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas import WeatherDashboardResponse
from app.services.weather_service import get_laguna_weather_dashboard

router = APIRouter(prefix="/weather", tags=["Weather"])


@router.get(
    "/laguna",
    response_model=WeatherDashboardResponse,
    summary="Dashboard de Clima, Ondas e Praias de Laguna",
    description="Retorna temperatura, vento, maré/ondas e recomendação ranqueada das praias de Laguna cruzando a direção do vento com os ventos abrigados.",
)
async def get_weather_dashboard(db: Session = Depends(get_db)):
    return await get_laguna_weather_dashboard(db)

