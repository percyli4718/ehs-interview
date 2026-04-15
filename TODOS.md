# TODOS - EHS 智能安保决策中台

## 安全审计修复 (2026-04-15 CSO Audit)

### CRITICAL (需立即修复)
- [ ] #1: Docker Compose 硬编码 Neo4j 凭证 (docker-compose.yml:101)
  - 修复：使用 `${NEO4J_AUTH:-neo4j/changeit_now}`
- [ ] #2: Docker Compose 硬编码 Postgres 凭证 (docker-compose.yml:124)
  - 修复：使用 `${POSTGRES_PASSWORD:-changeit_now}`
- [ ] #3: LangFuse 64 零弱加密密钥 (docker-compose.yml:159)
  - 修复：`openssl rand -hex 32` 生成随机密钥

### HIGH (近期修复)
- [ ] #4: API 端点无认证机制 (AgentController.java:39)
  - 修复：添加 API Key 认证中间件
- [ ] #5: CORS 允许所有请求头 (EhsApplication.java:38)
  - 修复：限制为具体头列表

### MEDIUM (计划修复)
- [ ] #6: Minio 默认凭据 (docker-compose.yml:51-52)
  - 修复：生成随机密码

---

## 功能增强

### 四级 Agent 完善
- [ ] 实现真实的 LLM 调用（当前为规则引擎）
- [ ] 添加更多事故类型和传感器数据支持
- [ ] 实现动态影响范围计算

### GraphRAG 优化
- [ ] 添加更多应急预案数据
- [ ] 优化 RRF 融合权重参数
- [ ] 测试不同 BGE Reranker 模型效果

### LLMOps
- [ ] 配置 Ragas 自动化评估
- [ ] 添加 LangFuse 自定义指标
- [ ] 实现评估报告自动生成

---

## 代码质量
- [ ] 添加 Java Controller 集成测试
- [ ] 添加 Python Agent 端到端测试
- [ ] 添加 Frontend 组件测试

---

## 文档
- [ ] 补充 API 接口文档
- [ ] 编写部署指南
- [ ] 添加面试演示脚本

---
*Last updated: 2026-04-15*
