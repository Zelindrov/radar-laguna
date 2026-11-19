from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rate_limit import SlidingWindowRateLimiter, get_client_ip
from app.core.security import (
    create_access_token,
    get_current_admin,
    hash_password,
    require_owner,
    verify_password,
)
from app.models import (
    Admin,
    CityNotice,
    Event,
    FerryReport,
    FerryTariff,
    MonitoredRoute,
    Place,
)
from app.schemas import AdminCreate, AdminPublic, LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["Auth"])

# Limite anti-força bruta: máximo 5 tentativas por IP a cada 60 segundos
login_rate_limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=60)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login de administrador",
    description="Autentica via JSON (email e senha) e retorna o token de acesso Bearer JWT.",
)
def login(login_data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = get_client_ip(request)
    login_rate_limiter.check_and_record(
        client_ip,
        detail="Muitas tentativas de login. Aguarde 1 minuto.",
    )

    email = login_data.email.strip().lower()
    admin = db.query(Admin).filter(Admin.email == email).first()

    if not admin or not verify_password(login_data.password, admin.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Conta de administrador inativa. Entre em contato com o proprietário.",
        )

    # Limpa o histórico do IP após login bem-sucedido
    login_rate_limiter.reset(client_ip)

    access_token = create_access_token(
        data={"sub": str(admin.id), "role": admin.role, "email": admin.email}
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        admin=AdminPublic.model_validate(admin),
    )


@router.get(
    "/me",
    response_model=AdminPublic,
    summary="Perfil do administrador logado",
    description="Retorna os dados públicos da conta atualmente autenticada.",
)
def get_me(current_admin: Admin = Depends(get_current_admin)):
    return AdminPublic.model_validate(current_admin)


@router.get(
    "/admins",
    response_model=list[AdminPublic],
    summary="Listar administradores",
    description="Lista todos os administradores cadastrados. Restrito a administradores com role 'owner'.",
)
def list_admins(
    db: Session = Depends(get_db),
    _: Admin = Depends(require_owner),
):
    admins = db.query(Admin).order_by(Admin.id).all()
    return [AdminPublic.model_validate(a) for a in admins]


@router.post(
    "/admins",
    response_model=AdminPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Criar novo administrador ou editor parceiro",
    description="Cadastra um novo admin ou parceiro (ex: Agora Laguna). Restrito a 'owner'.",
)
def create_admin(
    admin_in: AdminCreate,
    db: Session = Depends(get_db),
    _: Admin = Depends(require_owner),
):
    clean_email = admin_in.email.strip().lower()
    existing = db.query(Admin).filter(Admin.email == clean_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"O e-mail '{clean_email}' já está em uso por outro administrador.",
        )

    new_admin = Admin(
        name=admin_in.name.strip(),
        email=clean_email,
        password_hash=hash_password(admin_in.password),
        role=admin_in.role,
        is_active=True,
    )
    db.add(new_admin)
    db.commit()
    db.refresh(new_admin)

    return AdminPublic.model_validate(new_admin)


@router.delete(
    "/admins/{admin_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir acesso de editor parceiro",
    description="Remove uma conta de editor parceiro. Restrito a 'owner'; bloqueia autoexclusão e exclusão de contas owner.",
)
def delete_admin(
    admin_id: int,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(require_owner),
):
    target_admin = db.query(Admin).filter(Admin.id == admin_id).first()
    if not target_admin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Administrador não encontrado.",
        )

    if target_admin.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Você não pode excluir sua própria conta.",
        )

    if target_admin.role == "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Contas de proprietário não podem ser excluídas.",
        )

    # Desvincula referências históricas opcionais para manter integridade no SQLite e PostgreSQL
    db.query(Event).filter(Event.reviewed_by_id == admin_id).update(
        {Event.reviewed_by_id: None}, synchronize_session=False
    )
    db.query(Place).filter(Place.reviewed_by_id == admin_id).update(
        {Place.reviewed_by_id: None}, synchronize_session=False
    )
    db.query(FerryTariff).filter(FerryTariff.updated_by_id == admin_id).update(
        {FerryTariff.updated_by_id: None}, synchronize_session=False
    )
    db.query(FerryReport).filter(FerryReport.reported_by_id == admin_id).update(
        {FerryReport.reported_by_id: None}, synchronize_session=False
    )
    db.query(CityNotice).filter(CityNotice.created_by_id == admin_id).update(
        {CityNotice.created_by_id: None}, synchronize_session=False
    )
    db.query(MonitoredRoute).filter(MonitoredRoute.created_by_id == admin_id).update(
        {MonitoredRoute.created_by_id: None}, synchronize_session=False
    )

    db.delete(target_admin)
    db.commit()
    return None

