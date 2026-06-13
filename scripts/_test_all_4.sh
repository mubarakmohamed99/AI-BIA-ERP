#!/bin/sh
set -e
TOK=$(curl -sS -X POST -d 'username=admin&password=admin' \
      http://host.docker.internal:8000/api/v1/auth/token \
      | sed -n 's/.*"access_token":"\([^"]*\)".*/\1/p')

call() {
    APP=$1
    OBJ=$2
    ANA=$3
    PARAMS=$4
    echo "================================================"
    echo " $APP / $OBJ / $ANA"
    echo "================================================"
    RESP=$(curl -sS -w "\nHTTP_STATUS:%{http_code}" -m 90 \
      -X POST \
      -H "Authorization: Bearer $TOK" \
      -H 'Content-Type: application/json' \
      -d "{\"app\":\"$APP\",\"object\":\"$OBJ\",\"analysis\":\"$ANA\",\"params\":$PARAMS}" \
      http://host.docker.internal:8000/api/v1/analysis/run)
    echo "$RESP" | head -c 800
    echo ""
    echo ""
}

call crm        leads     win_probability  '{"days_window":365}'
call pos        products  top_sellers      '{"top_n":10,"horizon_weeks":4}'
call inventory  products  demand_forecast  '{"days_window":28,"horizon_days":7}'
call accounting cashflow  forecast         '{"horizon_days":14,"history_days":90}'
