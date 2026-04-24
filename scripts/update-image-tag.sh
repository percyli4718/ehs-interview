#!/bin/bash
# Update image tags in Helm values after successful CI build
# Usage: ./scripts/update-image-tag.sh <frontend-tag> <backend-tag> <ai-service-tag>
#
# This script is called by the GitHub Actions CI pipeline after a successful
# Docker build and push. It updates the image tags in the Helm values file,
# which triggers ArgoCD to auto-sync the new images to the cluster.

set -euo pipefail

FRONTEND_TAG=${1:-latest}
BACKEND_TAG=${2:-latest}
AI_SERVICE_TAG=${3:-latest}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HELM_VALUES="${SCRIPT_DIR}/../infra/helm/ehs/values.yaml"

if [ ! -f "$HELM_VALUES" ]; then
  echo "Error: Helm values file not found at $HELM_VALUES"
  exit 1
fi

# Use Python for reliable YAML manipulation
python3 << EOF
import yaml
import sys

with open("$HELM_VALUES", "r") as f:
    content = f.read()

# Preserve comments by doing targeted string replacement
# The values.yaml has simple "tag: latest" lines under each service
lines = content.split("\n")
new_lines = []
section = None
for line in lines:
    stripped = line.strip()
    # Detect which section we're in
    if stripped.startswith("frontend:"):
        section = "frontend"
    elif stripped.startswith("backend:"):
        section = "backend"
    elif stripped.startswith("aiService:"):
        section = "ai-service"
    elif stripped.startswith("elasticsearch:") or stripped.startswith("milvus:") or \
         stripped.startswith("neo4j:") or stripped.startswith("postgres:") or \
         stripped.startswith("redis:") or stripped.startswith("minio:") or \
         stripped.startswith("etcd:") or stripped.startswith("langfuse:") or \
         stripped.startswith("mlflow:") or stripped.startswith("clickhouse:") or \
         stripped.startswith("vllmService:"):
        section = "other"

    # Update tag only in our target sections
    if section == "frontend" and stripped.startswith("tag:"):
        indent = line[:len(line) - len(line.lstrip())]
        new_lines.append(f"{indent}tag: \"$FRONTEND_TAG\"")
    elif section == "backend" and stripped.startswith("tag:"):
        indent = line[:len(line) - len(line.lstrip())]
        new_lines.append(f"{indent}tag: \"$BACKEND_TAG\"")
    elif section == "ai-service" and stripped.startswith("tag:"):
        indent = line[:len(line) - len(line.lstrip())]
        new_lines.append(f"{indent}tag: \"$AI_SERVICE_TAG\"")
    else:
        new_lines.append(line)

with open("$HELM_VALUES", "w") as f:
    f.write("\n".join(new_lines))

print(f"Updated image tags: frontend=$FRONTEND_TAG, backend=$BACKEND_TAG, ai-service=$AI_SERVICE_TAG")
EOF

echo "Commit and push to trigger ArgoCD sync:"
echo "  git add infra/helm/ehs/values.yaml"
echo "  git commit -m \"ci: update image tags to frontend=$FRONTEND_TAG, backend=$BACKEND_TAG, ai-service=$AI_SERVICE_TAG\""
echo "  git push"
