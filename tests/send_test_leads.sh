#!/usr/bin/env bash
# Sends every test payload to the n8n webhook and prints the HTTP status + response.
#
# Usage:
#   ./tests/send_test_leads.sh http://localhost:5678/webhook-test/crm-leads-v2   (test URL, workflow open in the editor)
#   ./tests/send_test_leads.sh http://localhost:5678/webhook/crm-leads-v2        (production URL, workflow active)
#
# Tip: with the test URL, n8n only listens for ONE request each time you press
# "Listen for test event", so send files one by one: ./tests/send_test_leads.sh URL 01
set -euo pipefail
URL="${1:?Pass the webhook URL as first argument}"
FILTER="${2:-}"
DIR="$(cd "$(dirname "$0")/payloads" && pwd)"

for f in "$DIR"/${FILTER}*.json; do
  echo "== $(basename "$f")"
  curl -s -o /tmp/crm_resp.json -w "HTTP %{http_code}\n" \
       -X POST "$URL" -H "Content-Type: application/json" --data-binary "@$f"
  cat /tmp/crm_resp.json; echo; echo
done
