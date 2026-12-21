#!/usr/bin/env bash
# Sends a request every 0.5 s during a rolling update and counts failures.
# Usage: bash scripts/rollout-check.sh     (Ctrl+C to stop and see the summary)
NODE_IP=$(minikube ip)
URL="http://$NODE_IP:30080/health"
ok=0; fail=0
trap 'echo; echo "===== SUMMARY: $ok successful, $fail failed requests ====="; exit 0' INT
while true; do
  body=$(curl -s --max-time 2 -w ' HTTP:%{http_code}' "$URL")
  code=${body##*HTTP:}
  if [ "$code" = "200" ]; then ok=$((ok+1)); else fail=$((fail+1)); fi
  version=$(echo "$body" | grep -o '"version":"[^"]*"' | cut -d'"' -f4)
  echo "$(date +%T)  HTTP $code  version=$version  ok=$ok fail=$fail"
  sleep 0.5
done
