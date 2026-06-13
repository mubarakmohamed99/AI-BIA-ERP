#!/bin/sh
set -e
echo "=== getting token ==="
TOK=$(curl -sS -X POST -d 'username=admin&password=admin' \
      http://host.docker.internal:8000/api/v1/auth/token \
      | sed -n 's/.*"access_token":"\([^"]*\)".*/\1/p')
echo "token_len=${#TOK}"
echo
echo "=== calling /api/v1/analysis/run ==="
curl -sS -m 90 -w "\n--- HTTP %{http_code} ---\n" \
  -X POST \
  -H "Authorization: Bearer $TOK" \
  -H 'Content-Type: application/json' \
  -d '{"app":"crm","object":"customers","analysis":"rfm_segmentation","params":{"days_window":90,"k":4}}' \
  http://host.docker.internal:8000/api/v1/analysis/run
