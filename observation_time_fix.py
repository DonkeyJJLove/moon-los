def observation_stamp(e):
    import re
    from datetime import datetime, timezone
    m=re.fullmatch(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})",e["utc"])
    if not m: raise ValueError("invalid observation timestamp")
    base=datetime.fromisoformat(m[1]+m[3].replace("Z","+00:00")).astimezone(timezone.utc)
    return base,int((m[2] or "").ljust(9,"0"))

