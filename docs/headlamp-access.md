# Headlamp K8s Dashboard Access Guide

## Overview

Headlamp is a lightweight, extensible Kubernetes web UI dashboard deployed on the EHS K3s cluster.

**Resource footprint**: ~50MB RAM, very lightweight.

## Access

| Property | Value |
|----------|-------|
| URL | `https://localhost:30000` |
| Type | NodePort (port 30000) |
| Namespace | `headlamp` |
| Image | `ghcr.io/headlamp-k8s/headlamp:latest` |

NodePort 30000 is chosen to avoid conflicts with:
- K3s default ports (6443, 10250)
- EHS application ports (3000, 8080, 8081)
- Monitoring stack (9090, 3001, 9200, etc.)

## Authentication

Headlamp uses in-cluster kubeconfig for authentication.

### Option 1: Token-based Login (Recommended)

Generate an admin token:

```bash
kubectl -n headlamp create token headlamp-admin --duration=24h
```

1. Open `https://localhost:30000`
2. Select "Token" authentication method
3. Paste the token from the command above

### Option 2: Kubeconfig Login

If you have a valid kubeconfig file:

1. Open `https://localhost:30000`
2. Select "Kubeconfig" authentication method
3. Upload your `~/.kube/config` file

## Verification Commands

```bash
# Check pod status
kubectl get pods -n headlamp

# Check service
kubectl get svc -n headlamp

# View pod logs
kubectl logs -n headlamp deployment/headlamp

# Describe pod for events
kubectl describe pod -n headlamp -l app.kubernetes.io/name=headlamp
```

## Troubleshooting

### Pod not starting

```bash
# Check events
kubectl get events -n headlamp --sort-by='.lastTimestamp'

# Check image pull issues
kubectl describe pod -n headlamp -l app.kubernetes.io/name=headlamp
```

### Cannot access the dashboard

1. Verify the pod is Running: `kubectl get pods -n headlamp`
2. Verify the NodePort is mapped: `kubectl get svc -n headlamp`
3. Check if port 30000 is blocked by firewall: `sudo ufw status`
4. For remote access, set up port forwarding:
   ```bash
   ssh -L 30000:localhost:30000 user@k3s-server
   ```

### Token expired

Regenerate a new token:

```bash
kubectl -n headlamp create token headlamp-admin --duration=24h
```

### HTTPS certificate warning

Headlamp uses a self-signed certificate by default. Accept the browser warning or configure a custom certificate via Ingress.

## Architecture

```
User Browser
    │
    │ HTTPS (NodePort 30000)
    ▼
┌─────────────────────────┐
│  Headlamp Deployment     │
│  ghcr.io/headlamp-k8s/   │
│  headlamp:latest         │
│  ┌───────────────────┐   │
│  │ Headlamp Backend   │   │
│  │ (API Proxy)        │   │
│  └────────┬──────────┘   │
│           │              │
│           │ in-cluster   │
│           ▼              │
│  ┌───────────────────┐   │
│  │ K8s API Server    │   │
│  │ (ServiceAccount:  │   │
│  │  headlamp-admin)  │   │
│  └───────────────────┘   │
└─────────────────────────┘
```

The Headlamp backend runs as a proxy that authenticates using the `headlamp-admin` ServiceAccount (bound to `cluster-admin` ClusterRole) and exposes a web UI on port 443.
