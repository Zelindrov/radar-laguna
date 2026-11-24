from datetime import datetime, timedelta, timezone

LAGUNA_TZ = timezone(timedelta(hours=-3))

def normalize_datetime(dt: datetime) -> datetime:

    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)
