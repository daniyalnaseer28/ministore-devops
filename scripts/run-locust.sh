#!/usr/bin/env bash
# Starts the Locust web UI on http://<EC2-IP>:8089 targeting the app's NodePort.
NODE_IP=$(minikube ip)
docker rm -f ministore-locust 2>/dev/null
docker run -d --name ministore-locust --network host \
  -v "$(cd "$(dirname "$0")/.." && pwd)/load":/mnt/locust \
  locustio/locust -f /mnt/locust/locustfile.py --host "http://$NODE_IP:30080"
echo "Locust UI: http://<EC2-IP>:8089   (target host http://$NODE_IP:30080)"
