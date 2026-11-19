import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rate_limit import SlidingWindowRateLimiter, get_client_ip
from app.models import Place
from app.schemas import PlaceCreate, PlacePublic

router = APIRouter(prefix="/places", tags=["Places"])

# Proteção em memória por (ip_cliente, place_id) com cooldown de 5 minutos (300 segundos)
LIKE_COOLDOWN_CACHE: dict[tuple[str, int], float] = {}
LIKE_COOLDOWN_SECONDS = 300

# Trava anti-spam: máximo 3 envios públicos de locais por IP a cada 5 minutos
place_submit_limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=300)


@router.get(
    "",
    response_model=list[PlacePublic],
    summary="Listar locais aprovados do Guia Local",
    description="Lista pontos turísticos, restaurantes, comércios e locais aprovados ordenados por curtidas.",
)
def list_places(
    category: Optional[str] = Query(default=None, description="Filtrar por categoria"),
    neighborhood: Optional[str] = Query(default=None, description="Filtrar por bairro"),
    search: Optional[str] = Query(default=None, description="Busca parcial no nome ou descrição"),
    db: Session = Depends(get_db),
):
    query = db.query(Place).filter(Place.status == "approved")

    if category:
        query = query.filter(Place.category.ilike(category.strip()))

    if neighborhood:
        query = query.filter(Place.neighborhood.ilike(f"%{neighborhood.strip()}%"))

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(or_(Place.name.ilike(term), Place.description.ilike(term)))

    places = query.order_by(Place.likes_count.desc(), Place.name.asc()).all()
    return [PlacePublic.model_validate(p) for p in places]


@router.post(
    "",
    response_model=PlacePublic,
    status_code=status.HTTP_201_CREATED,
    summary="Sugerir novo local para o Guia Local",
    description="Envio público de sugestão de estabelecimento ou ponto de interesse. Salvo com status 'pending'.",
)
def submit_place(place_in: PlaceCreate, request: Request, db: Session = Depends(get_db)):
    place_submit_limiter.check_and_record(
        get_client_ip(request),
        detail="Limite de envios atingido. Aguarde alguns minutos antes de sugerir outro local.",
    )

    new_place = Place(
        name=place_in.name.strip(),
        category=place_in.category.strip(),
        description=place_in.description,
        neighborhood=place_in.neighborhood.strip(),
        address=place_in.address,
        phone=place_in.phone,
        instagram=place_in.instagram,
        website_url=place_in.website_url,
        image_url=place_in.image_url,
        submitter_name=place_in.submitter_name,
        submitter_contact=place_in.submitter_contact,
        likes_count=0,
        status="pending",  # Sempre forçado para moderação
    )
    db.add(new_place)
    db.commit()
    db.refresh(new_place)

    return PlacePublic.model_validate(new_place)


@router.post(
    "/{place_id}/like",
    response_model=PlacePublic,
    summary="Curtir um local aprovado",
    description="Incrementa likes_count em +1 para locais aprovados, com cooldown de 5 minutos por IP e local.",
)
def like_place(place_id: int, request: Request, db: Session = Depends(get_db)):
    place = (
        db.query(Place)
        .filter(Place.id == place_id, Place.status == "approved")
        .first()
    )
    if not place:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Local não encontrado ou ainda não aprovado.",
        )

    client_ip = request.client.host if request.client else "unknown"
    cache_key = (client_ip, place_id)
    now_ts = time.time()
    last_liked = LIKE_COOLDOWN_CACHE.get(cache_key)

    if last_liked and (now_ts - last_liked) < LIKE_COOLDOWN_SECONDS:
        remaining = int(LIKE_COOLDOWN_SECONDS - (now_ts - last_liked))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Você já curtiu este local recentemente. Tente novamente em {remaining} segundos.",
        )

    LIKE_COOLDOWN_CACHE[cache_key] = now_ts
    place.likes_count += 1
    db.commit()
    db.refresh(place)

    return PlacePublic.model_validate(place)
