#!/bin/bash
# EHS 生产环境全量快照创建脚本
# 用途: 保存当前完整的可运行环境状态，断电/重启后一键恢复
# 备份内容: K3s etcd + Docker 卷 + Docker Compose + Helm Chart + 项目源码

set -uo pipefail

SNAPSHOT_DIR="/data/ehs-snapshots"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
SNAPSHOT_NAME="ehs-snapshot-${TIMESTAMP}"
SNAPSHOT_PATH="${SNAPSHOT_DIR}/${SNAPSHOT_NAME}"

echo "========================================="
echo "  EHS 生产环境快照创建"
echo "========================================="
echo "快照名: ${SNAPSHOT_NAME}"
echo "时间: $(date)"
echo ""

mkdir -p "${SNAPSHOT_PATH}"

# ---- 1. K3s 配置备份 ----
echo "[1/7] 备份 K3s 配置..."
K3S_CONFIG="${SNAPSHOT_PATH}/k3s"
mkdir -p "${K3S_CONFIG}"
# 备份 kubeconfig
cp ~/.kube/config "${K3S_CONFIG}/kubeconfig.yaml" 2>/dev/null || true
# 备份 K3s 配置
cp /etc/rancher/k3s/k3s.yaml "${K3S_CONFIG}/k3s.yaml" 2>/dev/null || true
echo "  kubeconfig: $(du -sh "${K3S_CONFIG}" | cut -f1)"
echo "  注意: K3s SQLite 数据库需要手动备份:"
echo "    sudo cp -a /var/lib/rancher/k3s/server/db /data/ehs-snapshots/${SNAPSHOT_NAME}/k3s-db/"

# ---- 2. K8s 资源配置导出 ----
echo "[2/7] 导出 K8s 资源配置..."
K8S_DIR="${SNAPSHOT_PATH}/k8s"
mkdir -p "${K8S_DIR}"
for ns in ehs gitlab; do
  ns_resources="${K8S_DIR}/${ns}"
  mkdir -p "${ns_resources}"
  for kind in deployments services configmaps secrets persistentvolumeclaims statefulsets; do
    echo "  ${ns}/${kind}..."
    kubectl get "$kind" -n "$ns" -o yaml > "${ns_resources}/${kind}.yaml" 2>/dev/null || \
      kubectl get "$kind" -n "$ns" -o yaml --kubeconfig ~/.kube/config > "${ns_resources}/${kind}.yaml" 2>/dev/null || true
  done
done
echo "  storageclasses..."
kubectl get storageclass -o yaml --kubeconfig ~/.kube/config > "${K8S_DIR}/storageclasses.yaml" 2>/dev/null || true
echo "  pvs..."
kubectl get pv -o yaml --kubeconfig ~/.kube/config > "${K8S_DIR}/pvs.yaml" 2>/dev/null || true

# ---- 3. Docker Compose 配置备份 ----
echo "[3/7] 备份 Docker Compose..."
mkdir -p "${SNAPSHOT_PATH}/compose"
cp /data/tmp/.worktrees/ehs-interview/docker-compose.yml "${SNAPSHOT_PATH}/compose/" 2>/dev/null || \
  cp ./docker-compose.yml "${SNAPSHOT_PATH}/compose/" 2>/dev/null || true

# ---- 4. Helm Chart 备份 ----
echo "[4/7] 备份 Helm Chart..."
mkdir -p "${SNAPSHOT_PATH}/helm"
cp -r /data/tmp/.worktrees/ehs-interview/infra/helm/ehs "${SNAPSHOT_PATH}/helm/" 2>/dev/null || \
  cp -r ./infra/helm/ehs "${SNAPSHOT_PATH}/helm/" 2>/dev/null || true

# ---- 5. Docker 卷数据备份 ----
echo "[5/7] 备份 Docker 卷数据..."
VOL_DIR="${SNAPSHOT_PATH}/volumes"
mkdir -p "${VOL_DIR}"

ALL_VOLS=$(docker volume ls --format '{{.Name}}' | grep ehs-interview || true)
if [ -n "$ALL_VOLS" ]; then
  for vol in $ALL_VOLS; do
    vol_size=$(docker run --rm -v "$vol:/data" alpine du -sh /data 2>/dev/null | cut -f1 || echo "?")
    echo "  -> $vol ($vol_size)"
    docker run --rm \
      -v "$vol:/source:ro" \
      -v "${VOL_DIR}:/backup" \
      alpine tar czf "/backup/${vol}.tar.gz" -C /source . 2>/dev/null || true
  done
else
  echo "  无 EHS 相关 Docker 卷"
fi

# ---- 6. Docker 镜像列表 ----
echo "[6/7] 导出 Docker 镜像列表..."
docker images --format '{{.Repository}}:{{.Tag}}' | sort > "${SNAPSHOT_PATH}/docker-images.txt" 2>/dev/null || true
echo "  共 $(wc -l < "${SNAPSHOT_PATH}/docker-images.txt") 个镜像"

# ---- 7. Helm Release 状态 ----
echo "[7/7] 导出 Helm Release 状态..."
helm ls -A > "${SNAPSHOT_PATH}/helm-releases.txt" 2>/dev/null || echo "  无 Helm releases" > "${SNAPSHOT_PATH}/helm-releases.txt"
# 导出每个 release 的 values
for ns in ehs; do
  helm list -n "$ns" -o json 2>/dev/null | python3 -c "
import json, sys
try:
    releases = json.load(sys.stdin)
    for r in releases:
        print(r.get('name', ''))
except: pass
" 2>/dev/null | while read name; do
    if [ -n "$name" ]; then
      helm get values "$name" -n "$ns" > "${SNAPSHOT_PATH}/helm-values-${name}.yaml" 2>/dev/null || true
    fi
  done
done

# ---- 汇总 ----
TOTAL_SIZE=$(du -sh "${SNAPSHOT_PATH}" | cut -f1)
echo ""
echo "========================================="
echo "  快照创建完成"
echo "========================================="
echo "快照路径: ${SNAPSHOT_PATH}"
echo "总大小: ${TOTAL_SIZE}"
echo ""
echo "目录结构:"
find "${SNAPSHOT_PATH}" -maxdepth 2 -type f -exec ls -lh {} \; | awk '{print "  " $NF " (" $5 ")"}'
echo ""
echo "恢复命令: bash scripts/restore-snapshot.sh ${SNAPSHOT_NAME}"
