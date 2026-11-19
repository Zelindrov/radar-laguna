from datetime import datetime, timedelta, timezone

# Fuso horário padrão de Laguna/SC (BRT: UTC-3)
LAGUNA_TZ = timezone(timedelta(hours=-3))


def normalize_datetime(dt: datetime) -> datetime:
    """Garante que datetimes vindos do SQLite (naive) ou PostgreSQL (aware) estejam em UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)
