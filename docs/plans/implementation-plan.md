# EHS 统一编排平台 - 本机落地实施方案

## 概述

基于笔记本（23GB RAM, K3s 已安装）的全量实施方案，覆盖 DevSecOps + MLOps + LLMOps 三柱一体平台。

## 执行策略

使用 Subagent-Driven Development：每个 Phase 派送独立子代理，完成后进行 spec 审查 + 代码质量审查。

## Phase 清单

### Phase 1: K3s 连接修复 + 真实集群数据
- **目标**：后端能查询真实 K8s 数据
- **文件**：`backend/pom.xml`, `backend/src/main/java/com/ehs/interfaces/controller/InfrastructureController.java`

### Phase 2: Helm Charts 创建
- **目标**：Kustomize manifests → Helm Chart
- **文件**：`infra/helm/ehs/` 目录下全部模板
- **子目录**：infra subchart, app subchart

### Phase 3: Ansible K3s 部署剧本
- **目标**：一键自动化部署 K3s + 组件 + EHS
- **文件**：`infra/ansible/` 目录下全部剧本和角色

### Phase 4: GitHub Actions CI 安全增强
- **目标**：Trivy 扫描 + quality-gate 汇总
- **文件**：`.github/workflows/ci.yml`

### Phase 5: ArgoCD GitOps CD
- **目标**：GitOps 自动部署
- **文件**：`infra/argocd/` 目录下应用定义

### Phase 6: Headlamp K8s 可视化
- **目标**：Web UI 管理 K8s
- **文件**：`infra/ansible/roles/headlamp/`

### Phase 7: 后端真实数据 API
- **目标**：LangFuse + MLflow + K8s + LLMOps 聚合
- **文件**：3 个新 Controller + 1 个修改

### Phase 8: 前端 DevSecOps Pipeline Dashboard
- **目标**：流水线可视化页面
- **文件**：`frontend/src/pages/DevSecOpsPipeline.tsx`

### Phase 9: 前端 LLMOps Cost & ROI Dashboard
- **目标**：成本/ROI/Trace 链路页面
- **文件**：`frontend/src/pages/LLMOpsCost.tsx`

### Phase 10: 前端 MLOps Model Registry
- **目标**：模型注册表页面
- **文件**：`frontend/src/pages/MLOpsRegistry.tsx`

## 约束

- 生产级质量，可简化但不降级
- 保持现有接口兼容
- 所有 Helm/Ansible 配置使用 values 参数化
- CI/CD 失败时输出详细报告
