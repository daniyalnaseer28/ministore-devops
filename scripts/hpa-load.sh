#!/usr/bin/env bash
# Gradually increases CPU load on product-service to demonstrate the HPA.
# Usage: bash scripts/hpa-load.sh
NS=ministore
URL=http://product-service:5002/api/products/report

show() {
  echo "---- $(date +%T) ----"
  kubectl -n $NS get hpa product-service-hpa
  kubectl -n $NS get pods -l app=product-service --no-headers | awk '{print "  "$1"  "$3}'
}

echo "== Baseline (no extra load) =="
show

kubectl -n $NS create deployment load-generator --image=busybox:1.36 --replicas=1 -- \
  /bin/sh -c "while true; do wget -q -O- $URL > /dev/null; done"

for level in 1 2 4 6; do
  echo
  echo "================ LOAD LEVEL: $level generator pod(s) ================"
  kubectl -n $NS scale deployment load-generator --replicas=$level
  for i in 1 2 3 4; do show; sleep 15; done
done

echo
read -r -p "Load is at maximum. Take your screenshots, then press ENTER to stop the load... "
kubectl -n $NS delete deployment load-generator
echo "Load stopped. Watching scale-down (Ctrl+C to exit)..."
kubectl -n $NS get hpa product-service-hpa -w
