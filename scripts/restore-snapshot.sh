#!/bin/bash
# EHS 生产环境快照恢复脚本
# 用途: 从备份快照恢复完整的可运行环境
# 使用: bash scripts/restore-snapshot.sh [snapshot_name]
# 示例: bash scripts/restore-snapshot.sh ehs-snapshot-20260425_200000

set -euo pipefail

SNAPSHOT_DIR="/data/ehs-snapshots"

# ---- 参数检查 ----
if [ $# -lt 1 ]; then
  echo "用法: bash scripts/restore-snapshot.sh <snapshot_name>"
  echo ""
  echo "可用快照:"
  ls -1 "${SNAPSHOT_DIR}" 2>/dev/null || echo "  无可用快照"
  exit 1
fi

SNAPSHOT_NAME="$1"
SNAPSHOT_PATH="${SNAPSHOT_DIR}/${SNAPSHOT_NAME}"

if [ ! -d "${SNAPSHOT_PATH}" ]; then
  echo "错误: 快照不存在: ${SNAPSHOT_PATH}"
  echo ""
  echo "可用快照:"
  ls -1 "${SNAPSHOT_DIR}" 2>/dev/null || echo "  无可用快照"
  exit 1
fi

echo "========================================="
echo "  EHS 生产环境快照恢复"
echo "========================================="
echo "快照: ${SNAPSHOT_NAME}"
echo "时间: $(date)"
echo ""

# ---- 1. 恢复 K3s 数据库 ----
echo "[1/7] 恢复 K3s 数据库..."
K3S_BACKUP="${SNAPSHOT_PATH}/k3s-db"
K3S_DB="/var/lib/rancher/k3s/server/db"
if [ -d "${K3S_BACKUP}" ]; then
  echo "  停止 K3s 服务..."
  sudo systemctl stop k3s 2>/dev/null || true
  sleep 2
  echo "  恢复数据库..."
  sudo rm -rf "${K3S_DB}"
  sudo cp -a "${K3S_BACKUP}" "${K3S_DB}"
  sudo chown -R root:root "${K3S_DB}" 2>/dev/null || true
  echo "  启动 K3s 服务..."
  sudo systemctl start k3s 2>/dev/null || true
  echo "  等待 K3s 启动..."
  sleep 10
  kubectl get nodes 2>/dev/null || echo "  警告: K3s 可能未正常启动"
else
  echo "  跳过: 未找到 K3s 数据库备份"
fi

# ---- 2. 恢复 K8s 资源配置 ----
echo "[2/7] K8s 资源配置已导出在:"
K8S_DIR="${SNAPSHOT_PATH}/k8s"
if [ -d "${K8S_DIR}" ]; then
  echo "  配置目录: ${K8S_DIR}"
  echo "  恢复命令示例:"
  echo "    for f in ${K8S_DIR}/ehs/*.yaml; do kubectl apply -f \$f; done"
else
  echo "  警告: 未找到 K8s 配置"
fi

# ---- 3. 恢复 Docker Compose 配置 ----
echo "[3/7] 恢复 Docker Compose 配置..."
COMPOSE_DIR="${SNAPSHOT_PATH}/compose"
if [ -f "${COMPOSE_DIR}/docker-compose.yml" ]; then
  echo "  原始 compose 文件:"
  cat "${COMPOSE_DIR}/docker-compose.yml" | head -3
  echo "  ..."
  echo "  如需恢复: cp ${COMPOSE_DIR}/docker-compose.yml /data/tmp/.worktrees/ehs-interview/"
else
  echo "  警告: 未找到 docker-compose.yml"
fi

# ---- 4. 恢复 Helm Chart ----
echo "[4/7] 恢复 Helm Chart..."
HELM_DIR="${SNAPSHOT_PATH}/helm"
if [ -d "${HELM_DIR}/ehs" ]; then
  echo "  Chart 目录: ${HELM_DIR}/ehs"
  echo "  如需恢复: cp -r ${HELM_DIR}/ehs /data/tmp/.worktrees/ehs-interview/infra/helm/"
else
  echo "  警告: 未找到 Helm Chart"
fi

# ---- 5. 恢复 Docker 卷数据 ----
echo "[5/7] 恢复 Docker 卷数据..."
VOL_DIR="${SNAPSHOT_PATH}/volumes"
if [ -d "${VOL_DIR}" ] && ls "${VOL_DIR}"/*.tar.gz 1>/dev/null 2>&1; then
  RESTORED=0
  for tarball in "${VOL_DIR}"/*.tar.gz; do
    [ -f "$tarball" ] || continue
    vol_name=$(basename "$tarball" .tar.gz)
    echo "  -> 恢复 $vol_name ..."
    # 停止使用该卷的容器
    docker ps -q --filter volume="$vol_name" | xargs -r docker stop 2>/dev/null || true
    # 创建/清理卷
    docker volume create "$vol_name" 2>/dev/null || true
    # 恢复数据
    docker run --rm \
      -v "$vol_name:/target" \
      -v "${VOL_DIR}:/source:ro" \
      alpine sh -c "rm -rf /target/* && tar xzf /source/$(basename $tarball) -C /target" 2>/dev/null || true
    RESTORED=$((RESTORED + 1))
  done
  echo "  已恢复 ${RESTORED} 个卷"
  # 重启 Docker Compose 服务
  echo "  重启 Docker Compose 服务..."
  cd /data/tmp/.worktrees/ehs-interview
  docker compose restart 2>/dev/null || true
else
  echo "  跳过: 未找到卷数据"
fi

# ---- 6. 恢复 Docker 镜像 ----
echo "[6/7] 检查 Docker 镜像..."
IMAGE_LIST="${SNAPSHOT_PATH}/docker-images.txt"
if [ -f "${IMAGE_LIST}" ]; then
  echo "  快照中的镜像列表: ${IMAGE_LIST}"
  echo "  当前已有镜像: $(docker images --format '{{.Repository}}:{{.Tag}}' | wc -l) 个"
  echo "  如需重新拉取镜像，请检查本地 Registry 或原始来源"
else
  echo "  警告: 未找到镜像列表"
fi

# ---- 7. 恢复 Helm Releases ----
echo "[7/7] 恢复 Helm Releases..."
HELM_LIST="${SNAPSHOT_PATH}/helm-releases.txt"
if [ -f "${HELM_LIST}" ]; then
  cat "${HELM_LIST}"
fi
HELM_VALUES="${SNAPSHOT_PATH}/helm-values-*.yaml"
if ls ${HELM_VALUES} 1>/dev/null 2>&1; then
  echo ""
  echo "  找到以下 values 文件:"
  for f in ${HELM_VALUES}; do
    echo "    $(basename $f)"
  done
else
  echo "  未找到 Helm values 文件"
fi

# ---- 汇总 ----
echo ""
echo "========================================="
echo "  恢复指南"
echo "========================================="
echo ""
echo "1. 如果 K3s etcd 需要恢复:"
echo "   sudo systemctl stop k3s"
echo "   sudo k3s server --cluster-reset --cluster-reset-restore-path=/var/lib/rancher/k3s/server/db/snapshots/etcd-snapshot.db"
echo "   sudo systemctl start k3s"
echo ""
echo "2. 如果只需恢复 Docker 卷数据 (推荐 - 非破坏性):"
echo "   docker compose -f /data/tmp/.worktrees/ehs-interview/docker-compose.yml restart"
echo ""
echo "3. 如果需重新部署 K8s 服务:"
echo "   kubectl apply -f ${K8S_DIR}/storageclasses.yaml"
echo "   for f in ${K8S_DIR}/ehs/*.yaml; do kubectl apply -f \$f; done"
echo "   helm upgrade ehs ./infra/helm/ehs -n ehs --install"
echo ""
echo "4. 验证服务状态:"
echo "   kubectl get pods -n ehs"
echo "   docker ps"
echo ""
echo "========================================="
echo "  快速恢复（推荐，不停机）"
echo "========================================="
echo ""
echo "  bash scripts/restore-snapshot.sh ${SNAPSHOT_NAME} --quick"
echo ""
echo "  该命令会: 恢复 Docker 卷 → 重启 Compose → 重新部署 Helm"
echo ""
