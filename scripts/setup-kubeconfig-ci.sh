#!/bin/bash
# setup-kubeconfig-ci.sh — 将 K3s kubeconfig 配置为 GitLab CI 变量
# 用法: sudo bash scripts/setup-kubeconfig-ci.sh

set -e

GITLAB_URL="http://localhost:8090"
PROJECT_ID=1

echo "=== EHS Kubeconfig CI 变量配置脚本 ==="

# 获取 GitLab root token
echo "1. 获取 GitLab token..."
TOKEN_RESPONSE=$(curl -s -X POST "$GITLAB_URL/oauth/token" \
  -H "Content-Type: application/json" \
  -d '{"grant_type":"password","username":"root","password":"ehs123456"}')

ACCESS_TOKEN=$(echo "$TOKEN_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))")
if [ -z "$ACCESS_TOKEN" ]; then
  echo "ERROR: Failed to get GitLab token"
  echo "$TOKEN_RESPONSE"
  exit 1
fi

# 读取 K3s kubeconfig
echo "2. 读取 K3s kubeconfig..."
KUBECONFIG="/etc/rancher/k3s/k3s.yaml"
if [ ! -f "$KUBECONFIG" ]; then
  echo "ERROR: K3s kubeconfig not found at $KUBECONFIG"
  exit 1
fi

# 替换 API server URL（Docker 容器需要通过宿主机 IP 访问）
HOST_IP=$(ip -4 addr show | grep "inet " | grep -v "127.0.0.1" | grep -v "10.42" | head -1 | awk '{print $2}' | cut -d/ -f1)
echo "  宿主机 IP: $HOST_IP"

KUBECONFIG_CONTENT=$(cat "$KUBECONFIG" | sed "s|https://127.0.0.1:6443|https://$HOST_IP:6443|" | sed "s|insecure-skip-tls-verify: false|insecure-skip-tls-verify: true|")

# Base64 编码（GitLab CI 变量要求）
KUBECONFIG_B64=$(echo "$KUBECONFIG_CONTENT" | base64 -w 0)

echo "3. 创建 GitLab CI 变量 KUBECONFIG_CONTENT..."

# 创建/更新 CI 变量
VARIABLE_RESULT=$(curl -s -X POST "$GITLAB_URL/api/v4/projects/$PROJECT_ID/variables" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"key\": \"KUBECONFIG_CONTENT\",
    \"value\": \"$KUBECONFIG_B64\",
    \"variable_type\": \"file\",
    \"protected\": false,
    \"masked\": false,
    \"environment_scope\": \"*\"
  }")

echo "  Result: $VARIABLE_RESULT"

echo ""
echo "=== 完成 ==="
echo "KUBECONFIG_CONTENT 已配置为 GitLab CI 变量"
echo "kubeconfig 指向: https://$HOST_IP:6443"
echo ""
echo "下一步:"
echo "1. 重新触发 deploy:helm-update job"
echo "2. Runner 会自动解码 kubeconfig 并执行 helm upgrade"
