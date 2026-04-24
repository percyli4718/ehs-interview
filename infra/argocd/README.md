# ArgoCD GitOps CD Setup

This directory contains ArgoCD Application definitions for the EHS intelligent security decision platform.

## Architecture

```
GitHub (main) ──→ GitHub Actions CI ──→ Docker images pushed
                                             │
                                             ▼
                                    values.yaml updated
                                             │
                                             ▼
                                    ArgoCD auto-syncs ──→ K3s cluster
```

## Quick Start

### 1. Install ArgoCD on K3s

```bash
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
```

Wait for all pods to be running:

```bash
kubectl wait --for=condition=available --timeout=300s -n argocd deployment/argocd-server
```

### 2. Get Admin Password

```bash
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d
echo
```

The username is `admin`.

### 3. Access ArgoCD UI

```bash
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

Open https://localhost:8080 in your browser (accept the self-signed certificate warning).

### 4. Apply EHS Application Definitions

```bash
# Apply the app-of-apps (which in turn creates the ehs application)
kubectl apply -f infra/argocd/app-of-apps.yml

# Or apply via kustomize
kubectl apply -k infra/argocd/
```

### 5. Verify Sync Status

```bash
kubectl -n argocd get applications
argocd app list
argocd app sync ehs
```

## How Sync Works

1. Developer pushes code to `main` branch
2. GitHub Actions CI pipeline runs:
   - Unit tests → RAGAS evaluation → Agent evaluation → Security scan → Quality gate → Docker build
3. After successful build, Docker images are pushed to registry with new tags
4. CI workflow updates `infra/helm/ehs/values.yaml` with new image tags via `scripts/update-image-tag.sh`
5. Commit is pushed to `main` with updated values
6. ArgoCD detects the change in the Git repo (polling every 3 minutes by default)
7. ArgoCD auto-syncs the Helm chart to the K3s cluster
8. If drift occurs (manual kubectl changes), `selfHeal: true` automatically reconciles back to Git state

## File Structure

| File | Purpose |
|------|---------|
| `application.yml` | ArgoCD Application definition for the EHS Helm chart |
| `app-of-apps.yml` | App-of-Apps pattern — manages all EHS-related applications |
| `kustomization.yml` | Kustomize configuration for bulk application |

## Scaling to Additional Applications

To add more applications (e.g., monitoring, logging), add new `Application` resources in this directory. The `app-of-apps.yml` will automatically discover and manage them since it points to the `infra/argocd/` path.

Example:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: ehs-monitoring
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/<REPO>/ehs-interview.git
    targetRevision: main
    path: infra/helm/monitoring
  destination:
    server: https://kubernetes.default.svc
    namespace: monitoring
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
```

## Troubleshooting

### Application stuck in "Unknown" state

```bash
kubectl -n argocd describe application ehs
argocd app get ehs
```

### Sync failed

```bash
argocd app diff ehs    # Show drift
argocd app sync ehs    # Force sync
argocd app history ehs # Show sync history
```

### Image not updating

Check that `values.yaml` has the correct image tag and that ArgoCD has synced the latest commit:

```bash
kubectl -n argocd get application ehs -o yaml | grep -A5 source
```

## CI Integration

After a successful CI build, update image tags and push to trigger ArgoCD sync:

```bash
./scripts/update-image-tag.sh <frontend-tag> <backend-tag> <ai-service-tag>
git add infra/helm/ehs/values.yaml
git commit -m "ci: update image tags"
git push
```
