"""Read-only, bounded Cloudflare connectivity probe. No inference or mutation."""
import json
import os
import re
import sys
import urllib.request
import urllib.error

token = os.environ.get("CLOUDFLARE_API_TOKEN", "")
account = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
print("API_TOKEN_PRESENT:", "YES" if token.strip() else "NO")
print("ACCOUNT_ID_PRESENT:", "YES" if account.strip() else "NO")
print("ACCOUNT_ID_HEX32_AFTER_TRIM:", "YES" if re.fullmatch(r"[a-fA-F0-9]{32}", account.strip()) else "NO")
token, account = token.strip(), account.strip()
if not token or not re.fullmatch(r"[a-fA-F0-9]{32}", account):
    print("CLOUDFLARE_CREDENTIALS_MISSING_OR_ACCOUNT_ID_INVALID")
    sys.exit(1)
BASE = "https://api.cloudflare.com/client/v4"
def get(path):
    req = urllib.request.Request(BASE + path, headers={"Authorization": "Bearer " + token, "Accept": "application/json"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            data = json.loads(res.read(2_000_000))
            return res.status, data
    except urllib.error.HTTPError as err:
        return err.code, {}
    except (urllib.error.URLError, TimeoutError, ValueError):
        return 0, {}
def ok(status, data):
    return status == 200 and data.get("success") is True
prefix = "/accounts/" + account
status, data = get(prefix)
account_ok = ok(status, data) and (data.get("result") or {}).get("id") == account
print("ACCOUNT_ACCESS:", "PASS" if account_ok else "FAIL", "HTTP", status)
if not account_ok:
    sys.exit(1)
status, data = get(prefix + "/workers/account-settings")
settings_ok = ok(status, data)
usage = (data.get("result") or {}).get("default_usage_model") if settings_ok else None
print("WORKERS_SETTINGS:", "PASS" if settings_ok else "FAIL", "HTTP", status)
print("DEFAULT_USAGE_MODEL:", usage if usage in ("standard", "bundled", "unbound", "free") else "UNKNOWN")
status, data = get(prefix + "/ai/models/search?search=gemma-4-26b-a4b-it")
models = data.get("result")
if isinstance(models, dict):
    models = models.get("models", [])
model_ok = ok(status, data) and isinstance(models, list) and any(isinstance(m, dict) and m.get("name") == "@cf/google/gemma-4-26b-a4b-it" for m in models)
print("MODEL_CATALOG:", "PASS" if model_ok else "UNVERIFIED", "HTTP", status)
status, data = get(prefix + "/subscriptions")
subs = data.get("result")
print("SUBSCRIPTIONS_READ:", "PASS" if ok(status, data) and isinstance(subs,list) else "UNAVAILABLE", "HTTP", status)
# The account settings usage_model and a catalog lookup are not proof of the billing plan.
# Do not display subscriptions, user details, account identifiers, or response bodies.
print("FREE_PLAN:", "OWNER_DASHBOARD_CONFIRMATION_REQUIRED")
print("INFERENCE_CALLS=0; DEPLOYMENTS=0; BILLING_MUTATIONS=0")
if not settings_ok:
    sys.exit(1)
