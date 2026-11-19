from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import Admin

settings = get_settings()
password_hasher = PasswordHash.recommended()

# HTTPBearer para autenticação no Swagger (/docs) e proteção de endpoints
security_bearer = HTTPBearer(
    auto_error=True,
    description="Informe o token JWT (apenas o token ou com o prefixo Bearer).",
)


def hash_password(password: str) -> str:
    """Gera hash seguro da senha usando Argon2 via pwdlib."""
    return password_hasher.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Verifica se a senha pura corresponde ao hash gerado."""
    return password_hasher.verify(plain, hashed)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Cria token JWT assinado com tempo de expiração."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta
        if expires_delta
        else timedelta(minutes=settings.access_token_expire_minutes)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> dict:
    """Decodifica e valida assinatura e expiração do token JWT."""
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de acesso expirado. Por favor faça login novamente.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de acesso inválido.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_admin(
    credentials: HTTPAuthorizationCredentials = Depends(security_bearer),
    db: Session = Depends(get_db),
) -> Admin:
    """Dependência que valida o token JWT e retorna o administrador ativo logado."""
    token = credentials.credentials
    payload = decode_access_token(token)

    admin_id_str = payload.get("sub")
    if not admin_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identificador de administrador ausente no token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        admin_id = int(admin_id_str)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identificador de administrador inválido.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    admin = db.query(Admin).filter(Admin.id == admin_id).first()
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Administrador não encontrado no sistema.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Conta de administrador inativa ou suspensa.",
        )

    return admin


def require_owner(current_admin: Admin = Depends(get_current_admin)) -> Admin:
    """Garante que apenas administradores com role 'owner' possam acessar a rota."""
    if current_admin.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operação restrita ao administrador proprietário (owner).",
        )
    return current_admin

