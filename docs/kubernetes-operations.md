# Kubernetes operations demonstration

Use the standard Deployment resources under `k8s/base/` for the rolling-update exercise.

```bash
kubectl apply -f k8s/base/
kubectl get all -n carebridge
kubectl scale deployment/carebridge-hms --replicas=4 -n carebridge
kubectl rollout status deployment/carebridge-hms -n carebridge
kubectl set image deployment/carebridge-hms web=YOUR_REGISTRY/carebridge-hms:NEW_TAG -n carebridge
kubectl rollout status deployment/carebridge-hms -n carebridge
kubectl rollout history deployment/carebridge-hms -n carebridge
kubectl rollout undo deployment/carebridge-hms -n carebridge
```

For Canary, install Argo Rollouts and use the manifests in `k8s/argo-rollouts/` instead of the baseline Deployment:

```bash
kubectl argo rollouts get rollout carebridge-hms -n carebridge
kubectl argo rollouts abort carebridge-hms -n carebridge
kubectl argo rollouts undo carebridge-hms -n carebridge
```

The Prometheus address and metric names in the analysis template must be adjusted to the actual monitoring installation and verified metrics. These commands are demonstration steps; capture actual terminal output in the report.
