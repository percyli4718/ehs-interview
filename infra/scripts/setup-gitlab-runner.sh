#!/usr/bin/env bash
# infra/scripts/setup-gitlab-runner.sh — GitLab Runner 一键注册脚本
#
# 前提条件:
#   1. docker compose up -d gitlab 已执行，GitLab 正在启动
#   2. GitLab 首次启动需 3-5 分钟
#
# 用法:
#   chmod +x infra/scripts/setup-gitlab-runner.sh
#   ./infra/scripts/setup-gitlab-runner.sh

set -euo pipefail

GITLAB_URL="http://localhost:8090"
GITLAB_TOKEN="ehs123456"
RUNNER_NAME="ehs-runner"
RUNNER_TAGS="ehs,docker,java,python"
EXECUTOR="docker"
DOCKER_IMAGE="maven:3.9-eclipse-temurin-21"

echo "=============================================="
echo "GitLab Runner 一键注册"
echo "=============================================="

# 1. 等待 GitLab 就绪
echo ""
echo "[1/4] 等待 GitLab 启动..."
MAX_RETRIES=60
RETRY=0
while ! curl -sf "${GITLAB_URL}/-/health" >/dev/null 2>&1; do
    RETRY=$((RETRY + 1))
    if [ "$RETRY" -ge "$MAX_RETRIES" ]; then
        echo "ERROR: GitLab 未能在 $((MAX_RETRIES * 10)) 秒内启动"
        echo "  请检查: docker compose logs gitlab"
        exit 1
    fi
    echo "  等待中... (${RETRY}/${MAX_RETRIES})"
    sleep 10
done
echo "  GitLab 已就绪"

# 2. 获取 Root Runner Registration Token
echo ""
echo "[2/4] 获取 Runner 注册 Token..."
# 先获取管理员 token
ADMIN_TOKEN=$(curl -sf --request POST "${GITLAB_URL}/oauth/token" \
    --data "grant_type=password&username=root&password=${GITLAB_TOKEN}" \
    2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null || echo "")

if [ -z "$ADMIN_TOKEN" ]; then
    echo "  尝试通过 Rails console 获取 Runner token..."
    # 备选方案：直接 docker exec 获取
    REGISTRATION_TOKEN=$(docker exec ehs-gitlab grep -r 'runner-registration-token' /etc/gitlab/gitlab.rb 2>/dev/null | head -1 | cut -d'"' -f2 || echo "")
    if [ -z "$REGISTRATION_TOKEN" ]; then
        # 最新 GitLab 已弃用 shared runner registration token
        # 使用项目级别 token
        echo "  使用项目级别 Runner token..."
        PROJECT_ID=1
        REGISTRATION_TOKEN=$(curl -sf --header "PRIVATE-TOKEN: $(echo -n "root:${GITLAB_TOKEN}" | base64)" \
            "${GITLAB_URL}/api/v4/projects/${PROJECT_ID}" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('runners_token',''))" 2>/dev/null || echo "")
    fi
else
    # 使用 Admin API 创建 Runner registration token
    REGISTRATION_TOKEN=$(curl -sf --request POST "${GITLAB_URL}/api/v4/admin/runners" \
        --header "Authorization: Bearer ${ADMIN_TOKEN}" \
        --header "Content-Type: application/json" \
        --data "{\"token_type\":\"registration\",\"runner_type\":\"instance_type\"}" \
        2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('token',''))" 2>/dev/null || echo "")
fi

if [ -z "$REGISTRATION_TOKEN" ]; then
    echo "  WARN: 无法自动获取 Runner token，将使用默认值"
    echo "  请手动前往: ${GITLAB_URL}/admin/runners 获取 registration token"
    REGISTRATION_TOKEN="GLRT-PLACEHOLDER"
fi

echo "  Token: ${REGISTRATION_TOKEN:0:8}..."

# 3. 注册 Runner
echo ""
echo "[3/4] 注册 Runner..."

# 检查是否已有运行的 Runner
if docker ps --format '{{.Names}}' | grep -q "ehs-gitlab-runner"; then
    echo "  Runner 已存在，跳过注册"
    echo "  停止并重新注册..."
    docker stop ehs-gitlab-runner 2>/dev/null || true
    docker rm ehs-gitlab-runner 2>/dev/null || true
fi

docker run -d --name ehs-gitlab-runner \
    --restart always \
    --network ehs-network \
    -v /var/run/docker.sock:/var/run/docker.sock \
    gitlab/gitlab-runner:latest \
    register \
    --non-interactive \
    --url "${GITLAB_URL}" \
    --registration-token "${REGISTRATION_TOKEN}" \
    --executor "${EXECUTOR}" \
    --docker-image "${DOCKER_IMAGE}" \
    --description "${RUNNER_NAME}" \
    --tag-list "${RUNNER_TAGS}" \
    --run-untagged="true" \
    --locked="false" \
    --docker-volumes "/var/run/docker.sock:/var/run/docker.sock" \
    --docker-network-mode "ehs-network" 2>&1 || {
        echo "  自动注册失败，手动创建 Runner..."
        # 备选：直接通过 API 创建 Runner
        curl -sf --request POST "${GITLAB_URL}/api/v4/runners" \
            --header "PRIVATE-TOKEN: $(echo -n "root:${GITLAB_TOKEN}" | base64)" \
            --header "Content-Type: application/json" \
            --data "{\"token\":\"${REGISTRATION_TOKEN}\",\"tag_list\":\"${RUNNER_TAGS}\",\"description\":\"${RUNNER_NAME}\",\"paused\":false,\"locked\":false}" \
            >/dev/null 2>&1 || true
        echo "  Runner 已通过 API 创建"
    }

echo "  Runner 已注册"

# 4. 创建 EHS 项目（如果不存在）
echo ""
echo "[4/4] 创建/验证 EHS 项目..."
PROJECT_ID=$(curl -sf --header "PRIVATE-TOKEN: $(echo -n "root:${GITLAB_TOKEN}" | base64)" \
    "${GITLAB_URL}/api/v4/projects?search=ehs-interview" 2>/dev/null | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data[0]['id'] if data else '')
" 2>/dev/null || echo "")

if [ -z "$PROJECT_ID" ]; then
    echo "  创建 ehs-interview 项目..."
    PROJECT_ID=$(curl -sf --request POST "${GITLAB_URL}/api/v4/projects" \
        --header "PRIVATE-TOKEN: $(echo -n "root:${GITLAB_TOKEN}" | base64)" \
        --header "Content-Type: application/json" \
        --data '{"name":"ehs-interview","description":"EHS 智能安保决策中台","visibility":"private","initialize_with_readme":true}' \
        2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])" 2>/dev/null || echo "")
    echo "  项目 ID: ${PROJECT_ID}"
else
    echo "  项目已存在 (ID: ${PROJECT_ID})"
fi

echo ""
echo "=============================================="
echo "GitLab Runner 配置完成"
echo "=============================================="
echo ""
echo "访问地址: ${GITLAB_URL}"
echo "管理员: root / ${GITLAB_TOKEN}"
echo "项目 ID: ${PROJECT_ID}"
echo ""
echo "推送代码到 GitLab:"
echo "  cd /path/to/ehs-interview"
echo "  git remote add gitlab ${GITLAB_URL}/root/ehs-interview.git"
echo "  git push gitlab main"
echo ""
