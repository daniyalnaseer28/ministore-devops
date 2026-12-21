#!/usr/bin/env bash
# Gives the jenkins user access to the Minikube cluster (run as the ubuntu user).
sudo mkdir -p /var/lib/jenkins/.kube
kubectl config view --flatten --minify | sudo tee /var/lib/jenkins/.kube/config > /dev/null
sudo chown -R jenkins:jenkins /var/lib/jenkins/.kube
sudo chmod 600 /var/lib/jenkins/.kube/config
echo "Testing as jenkins user:"
sudo -u jenkins kubectl get nodes
