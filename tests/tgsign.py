"""Telegram Mini App initData ni sinov uchun imzolash (haqiqiy Telegram imzosi bilan bir xil algoritm)."""
import hashlib, hmac, json, time
from urllib.parse import urlencode

def sign_init_data(token: str, user: dict, auth_date: int | None = None, extra: dict | None = None) -> str:
    fields = {"auth_date": str(auth_date if auth_date is not None else int(time.time())),
              "query_id": "AAH-test", "user": json.dumps(user, separators=(",", ":"), ensure_ascii=False)}
    fields.update(extra or {})
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)
