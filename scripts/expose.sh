#!/usr/bin/env bash
# Makes the app, Grafana and Prometheus reachable from your browser through the EC2 public IP.
#   http://<EC2-IP>:5000  -> MiniStore frontend (NodePort 30080)
#   http://<EC2-IP>:3000  -> Grafana            (NodePort 30300)
#   http://<EC2-IP>:9090  -> Prometheus         (NodePort 30090)
command -v socat >/dev/null || sudo apt-get install -y socat
NODE_IP=$(minikube ip)
pkill -f "socat TCP-LISTEN" 2>/dev/null
for map in 5000:30080 3000:30300 9090:30090; do
  nohup socat TCP-LISTEN:${map%%:*},fork,reuseaddr TCP:$NODE_IP:${map##*:} >/dev/null 2>&1 &
done
sleep 1
echo "Forwarding active:"
ss -ltnp | grep -E ':(5000|3000|9090) ' || true
