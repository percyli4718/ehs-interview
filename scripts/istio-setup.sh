#!/bin/bash
set -euo pipefail

# ==============================================================================
# Istio 一键安装脚本
#
# 在 K3s 集群中安装 Istio 控制平面并应用已有的 EHS 配置。
# 适用环境：本地 K3s 演示、测试集群、生产 K8s。
#
# 前置条件:
#   - kubectl 已安装且可访问目标集群
#   - 集群已就绪（kubectl get nodes 能看到节点）
#   - 有 sudo 权限（如需安装 istioctl）
#
# 使用:
#   ./scripts/istio-setup.sh              # 自动检测 istioctl
#   ISTIO_VERSION=1.24.0 ./scripts/istio-setup.sh  # 指定版本
# ==============================================================================

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ISTIO_VERSION="${ISTIO_VERSION:-1.24.0}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info()  { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn()  { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# ── Step 0: 检查前置条件 ──────────────────────────────────────────

check_prerequisites() {
    if ! command -v kubectl &>/dev/null; then
        log_error "kubectl not found. Please install it first."
        exit 1
    fi

    if ! kubectl get nodes &>/dev/null; then
        log_error "Cannot connect to Kubernetes cluster."
        exit 1
    fi

    log_info "Kubernetes cluster is reachable."
    kubectl cluster-info 2>/dev/null | head -2
}

# ── Step 1: 安装/检查 istioctl ────────────────────────────────────

ensure_istioctl() {
    if command -v istioctl &>/dev/null; then
        ISTIOCTL_VERSION=$(istioctl version --remote=false 2>/dev/null || echo "unknown")
        log_info "istioctl already installed: ${ISTIOCTL_VERSION}"
        return
    fi

    log_info "Downloading Istio ${ISTIO_VERSION}..."

    if command -v curl &>/dev/null; then
        curl -sL "https://github.com/istio/istio/releases/download/${ISTIO_VERSION}/istio-${ISTIO_VERSION}-linux-amd64.tar.gz" \
            -o "/tmp/istio.tar.gz"
    else
        log_error "curl not found. Please install curl or download istioctl manually."
        exit 1
    fi

    log_info "Extracting Istio..."
    tar xzf /tmp/istio.tar.gz -C /tmp/
    export PATH="/tmp/istio-${ISTIO_VERSION}/bin:$PATH"

    # 可选：安装到 PATH
    if [ -w /usr/local/bin ]; then
        cp /tmp/istio-${ISTIO_VERSION}/bin/istioctl /usr/local/bin/
        log_info "istioctl installed to /usr/local/bin/"
    else
        log_warn "istioctl extracted to /tmp/istio-${ISTIO_VERSION}/bin/"
        log_warn "Run: export PATH=/tmp/istio-${ISTIO_VERSION}/bin:\$PATH"
    fi

    rm -f /tmp/istio.tar.gz
}

# ── Step 2: 安装 Istio 控制平面 ─────────────────────────────────────

install_istiod() {
    log_info "Checking if Istio control plane is already installed..."

    if kubectl get deployment istiod -n istio-system &>/dev/null; then
        log_warn "Istio control plane (istiod) is already installed."
        log_warn "To reinstall, run: istioctl uninstall -y --purge"
        return
    fi

    log_info "Installing Istio control plane (demo profile)..."
    log_info "This will deploy: istiod, istio-ingressgateway, istio-egressgateway"

    istioctl install --set profile=demo -y

    log_info "Waiting for istiod to be ready..."
    kubectl rollout status deployment/istiod -n istio-system --timeout=120s || {
        log_warn "istiod rollout timed out. Check with: kubectl get pods -n istio-system"
    }
}

# ── Step 3: 启用 Namespace 自动注入 ──────────────────────────────────

enable_sidecar_injection() {
    local namespace="${1:-app}"

    log_info "Enabling automatic sidecar injection for namespace: ${namespace}"

    if ! kubectl get namespace "${namespace}" &>/dev/null; then
        log_warn "Namespace '${namespace}' does not exist. Creating it..."
        kubectl create namespace "${namespace}"
    fi

    kubectl label namespace "${namespace}" istio-injection=enabled --overwrite

    log_info "Sidecar injection enabled. New pods in '${namespace}' will get Envoy proxy."
}

# ── Step 4: 应用 EHS Istio 配置 ─────────────────────────────────────

apply_ehs_config() {
    local istio_dir="${PROJECT_ROOT}/infra/k8s/istio"

    if [ ! -d "${istio_dir}" ]; then
        log_error "Istio config directory not found: ${istio_dir}"
        exit 1
    fi

    log_info "Applying EHS Istio configurations from ${istio_dir}..."

    for file in "${istio_dir}"/*.yaml; do
        if [ -f "$file" ] && [ "$(basename "$file")" != "kustomization.yaml" ]; then
            log_info "  Applying: $(basename "$file")"
            kubectl apply -f "$file"
        fi
    done

    log_info "All Istio configurations applied."
}

# ── Step 5: 验证安装 ────────────────────────────────────────────────

verify_installation() {
    log_info "Verifying Istio installation..."
    echo ""

    echo "=== Control Plane Pods ==="
    kubectl get pods -n istio-system 2>/dev/null || log_warn "Cannot list istio-system pods"
    echo ""

    echo "=== Gateway ==="
    kubectl get gateway -A 2>/dev/null || log_warn "No gateways found"
    echo ""

    echo "=== VirtualServices ==="
    kubectl get virtualservice -A 2>/dev/null || log_warn "No virtual services found"
    echo ""

    echo "=== DestinationRules ==="
    kubectl get destinationrule -A 2>/dev/null || log_warn "No destination rules found"
    echo ""

    log_info "Verification complete."
}

# ── Main ────────────────────────────────────────────────────────────

main() {
    log_info "========================================"
    log_info "EHS Istio Setup"
    log_info "========================================"
    echo ""

    check_prerequisites
    echo ""

    ensure_istioctl
    echo ""

    install_istiod
    echo ""

    enable_sidecar_injection "app"
    echo ""

    apply_ehs_config
    echo ""

    verify_installation
    echo ""

    log_info "========================================"
    log_info "Istio setup complete!"
    log_info "========================================"
    echo ""
    log_info "Next steps:"
    log_info "  1. Redeploy your services to get sidecars injected:"
    log_info "     kubectl rollout restart deployment -n app"
    log_info "  2. Check sidecar injection:"
    log_info "     kubectl get pods -n app"
    log_info "  3. Access the Istio dashboard (optional):"
    log_info "     istioctl dashboard kiali"
}

main "$@"
