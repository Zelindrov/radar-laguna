import logging
import re
from datetime import datetime, timezone
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from app.models import Beach
from app.schemas import (
    BeachRecommendation,
    BeachResponse,
    MarineConditions,
    WeatherConditions,
    WeatherDashboardResponse,
)

logger = logging.getLogger(__name__)

# Coordenadas de Laguna, SC
LAGUNA_LAT = -28.495
LAGUNA_LON = -48.765
LAGUNA_MARINE_LAT = -28.50
LAGUNA_MARINE_LON = -48.75

OPEN_METEO_FORECAST_URL = (
    "https://api.open-meteo.com/v1/forecast"
    f"?latitude={LAGUNA_LAT}&longitude={LAGUNA_LON}"
    "&current=temperature_2m,wind_speed_10m,wind_direction_10m,weather_code"
    "&timezone=America%2FSao_Paulo"
)

OPEN_METEO_MARINE_URL = (
    "https://marine-api.open-meteo.com/v1/marine"
    f"?latitude={LAGUNA_MARINE_LAT}&longitude={LAGUNA_MARINE_LON}"
    "&current=wave_height,wave_period,wave_direction"
    "&timezone=America%2FSao_Paulo"
)

CARDINALS = ["N", "NE", "L", "SE", "S", "SO", "O", "NO"]
CARDINAL_NAMES = {
    "N": "Norte",
    "NE": "Nordeste",
    "L": "Leste",
    "SE": "Sudeste",
    "S": "Sul",
    "SO": "Sudoeste",
    "O": "Oeste",
    "NO": "Noroeste",
}
WIND_TOKEN_SYNONYMS = {
    "N": {"n", "norte"},
    "NE": {"ne", "nordeste"},
    "L": {"l", "leste", "este"},
    "SE": {"se", "sudeste"},
    "S": {"s", "sul"},
    "SO": {"so", "sw", "sudoeste"},
    "O": {"o", "w", "oeste"},
    "NO": {"no", "nw", "noroeste"},
}

WMO_DESCRIPTIONS = {
    0: "Céu limpo",
    1: "Predomínio de sol",
    2: "Parcialmente nublado",
    3: "Encoberto",
    45: "Nevoeiro",
    48: "Nevoeiro com geada",
    51: "Garoa leve",
    53: "Garoa moderada",
    55: "Garoa densa",
    61: "Chuva fraca",
    63: "Chuva moderada",
    65: "Chuva forte",
    80: "Pancadas de chuva leves",
    81: "Pancadas de chuva moderadas",
    82: "Pancadas de chuva intensas",
    95: "Trovoada",
    96: "Trovoada com granizo leve",
    99: "Trovoada com granizo forte",
}


def degrees_to_cardinal(degrees: Optional[float]) -> tuple[Optional[str], Optional[str]]:
    """Converte direção em graus (0-360) para código (ex.: 'NE') e nome ('Nordeste')."""
    if degrees is None:
        return None, None
    idx = int((degrees + 22.5) % 360 // 45)
    code = CARDINALS[idx]
    return code, CARDINAL_NAMES[code]


def classify_beach_recommendation(
    beach: Beach,
    wind_cardinal: Optional[str],
    wind_name: Optional[str],
    wind_speed: Optional[float],
) -> tuple[str, str]:
    """Cruza o vento atual com a condição de abrigo da praia em Laguna."""
    if not wind_cardinal or not wind_name:
        return "Moderada", "Condições meteorológicas não reportadas no momento."

    sheltered_raw = (beach.sheltered_winds or "").lower()
    sheltered_tokens = set(re.findall(r"[a-zà-ú]+", sheltered_raw))
    expected_tokens = WIND_TOKEN_SYNONYMS.get(
        wind_cardinal.upper(),
        {wind_cardinal.lower(), wind_name.lower()},
    )

    # Verifica por palavras exatas se o abrigo da praia cobre a direção do vento atual
    is_sheltered = bool(sheltered_tokens & expected_tokens) or ("todos" in sheltered_tokens)

    if is_sheltered:
        return (
            "Ideal hoje",
            f"Praia abrigada do vento {wind_name} ({wind_cardinal}). Orla com mar mais calmo e excelente conforto térmico.",
        )

    # Vento suave (< 12 km/h) garante boas condições mesmo sem abrigo completo
    if wind_speed is not None and wind_speed <= 12.0:
        return (
            "Ideal hoje",
            f"Vento fraco ({wind_speed:.1f} km/h de {wind_name}). Ótimo dia para curtir a faixa de areia e banho de mar.",
        )

    # Vento direto forte (> 20 km/h)
    if wind_speed is not None and wind_speed > 20.0:
        return (
            "Vento direto",
            f"Vento {wind_name} ({wind_cardinal}) incidindo aberto na orla a {wind_speed:.1f} km/h. Mar agitado e areia em suspensão.",
        )

    return (
        "Moderada",
        f"Vento {wind_name} ({wind_cardinal}) de intensidade média ({wind_speed or 15:.1f} km/h). Condições razoáveis para banho e caminhada.",
    )


async def get_laguna_weather_dashboard(db: Session) -> WeatherDashboardResponse:
    """Busca dados de clima e mar via Open-Meteo e retorna o dashboard com ranking de praias."""
    weather = WeatherConditions()
    marine = MarineConditions()

    # Consulta paralela resiliente com timeout de 6s
    async with httpx.AsyncClient(timeout=6.0) as client:
        try:
            resp_forecast = await client.get(OPEN_METEO_FORECAST_URL)
            if resp_forecast.status_code == 200:
                current_w = resp_forecast.json().get("current", {})
                weather.temperature_celsius = current_w.get("temperature_2m")
                weather.wind_speed_kmh = current_w.get("wind_speed_10m")
                w_dir = current_w.get("wind_direction_10m")
                weather.wind_direction_degrees = w_dir
                c_code, _ = degrees_to_cardinal(w_dir)
                weather.wind_direction_cardinal = c_code
                w_code = current_w.get("weather_code")
                weather.weather_code = w_code
                weather.weather_description = WMO_DESCRIPTIONS.get(w_code, "Tempo instável")
        except Exception as exc:
            logger.warning("Falha na consulta ao Open-Meteo Forecast: %s", exc)

        try:
            resp_marine = await client.get(OPEN_METEO_MARINE_URL)
            if resp_marine.status_code == 200:
                current_m = resp_marine.json().get("current", {})
                marine.wave_height_meters = current_m.get("wave_height")
                marine.wave_period_seconds = current_m.get("wave_period")
                m_dir = current_m.get("wave_direction")
                marine.wave_direction_degrees = m_dir
                m_code, _ = degrees_to_cardinal(m_dir)
                marine.wave_direction_cardinal = m_code
        except Exception as exc:
            logger.warning("Falha na consulta ao Open-Meteo Marine: %s", exc)

    # Classificação dinâmica de todas as praias cadastradas no banco
    beaches = db.query(Beach).order_by(Beach.display_order, Beach.id).all()
    _, wind_name = degrees_to_cardinal(weather.wind_direction_degrees)

    recommendations: list[BeachRecommendation] = []
    for beach in beaches:
        condition, reason = classify_beach_recommendation(
            beach=beach,
            wind_cardinal=weather.wind_direction_cardinal,
            wind_name=wind_name,
            wind_speed=weather.wind_speed_kmh,
        )
        recommendations.append(
            BeachRecommendation(
                beach=BeachResponse.model_validate(beach),
                condition=condition,
                sheltered_winds=beach.sheltered_winds,
                recommendation_reason=reason,
            )
        )

    # Ordenação por recomendação: Ideal hoje -> Moderada -> Vento direto
    priority = {"Ideal hoje": 0, "Moderada": 1, "Vento direto": 2}
    recommendations.sort(key=lambda r: (priority.get(r.condition, 1), r.beach.display_order))

    return WeatherDashboardResponse(
        timestamp=datetime.now(timezone.utc),
        location="Laguna, SC",
        weather=weather,
        marine=marine,
        beach_recommendations=recommendations,
    )

