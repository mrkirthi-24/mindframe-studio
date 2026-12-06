#!/usr/bin/env bash
# Runs the FreeLLMAPI container (github.com/tashfeenahmed/freellmapi) INSIDE this GitHub job, loads your free provider
# keys from the FREELLMAPI_KEYS secret, and exports FREELLM_BASE_URL / FREELLM_API_KEY for the next steps.
# No secret -> exits 0 (the pipeline then uses the offline script bank + automatic director).
set -euo pipefail

if [ -z "${FREELLMAPI_KEYS:-}" ]; then
  echo "::notice::FREELLMAPI_KEYS not set: free models off (offline script bank + automatic director). See SETUP.md."
  exit 0
fi

image="$(grep -v '^[[:space:]]*#' "$(dirname "$0")/../freellmapi.lock" | grep -m1 -E '\S')"
port=3001
admin_email="bot@localhost.local"
admin_pass="$(openssl rand -hex 16)"
export ENCRYPTION_KEY="$(openssl rand -hex 32)"

FREEAPI_CONFIG_JSON="$(ADMIN_EMAIL="$admin_email" ADMIN_PASS="$admin_pass" python3 -c '
import json, os, sys
try:
    keys = json.loads(os.environ["FREELLMAPI_KEYS"])
except ValueError as e:
    sys.exit(f"FREELLMAPI_KEYS is not valid JSON: {e}")
ok = isinstance(keys, list) and keys and all(isinstance(k, dict) and k.get("platform") and k.get("key") for k in keys)
if not ok:
    sys.exit("FREELLMAPI_KEYS must look like [{\"platform\":\"google\",\"key\":\"AIza...\"}, ...]")
print(json.dumps({"admin": {"email": os.environ["ADMIN_EMAIL"], "password": os.environ["ADMIN_PASS"]}, "keys": keys}))
')"
export FREEAPI_CONFIG_JSON

docker run -d --name freellmapi -p "127.0.0.1:${port}:${port}" -e ENCRYPTION_KEY -e FREEAPI_CONFIG_JSON "$image" >/dev/null

for i in $(seq 1 60); do
  curl -fsS "http://127.0.0.1:${port}/api/ping" >/dev/null 2>&1 && break
  if [ "$i" = 60 ]; then
    echo "::error::FreeLLMAPI did not start within 2 minutes"
    docker logs freellmapi 2>&1 | tail -40
    exit 1
  fi
  sleep 2
done

token="$(curl -fsS -X POST "http://127.0.0.1:${port}/api/auth/login" -H 'Content-Type: application/json' \
  -d "{\"email\":\"$admin_email\",\"password\":\"$admin_pass\"}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["token"])')"
key="$(curl -fsS "http://127.0.0.1:${port}/api/settings/api-key" -H "Authorization: Bearer $token" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["apiKey"])')"

echo "::add-mask::$key"
{
  echo "FREELLM_BASE_URL=http://127.0.0.1:${port}/v1"
  echo "FREELLM_API_KEY=$key"
} >> "${GITHUB_ENV:-/dev/null}"
echo "FreeLLMAPI running with $(python3 -c 'import json,os; print(len(json.loads(os.environ["FREELLMAPI_KEYS"])))') provider key(s)."
