# 李双全 | AI 大模型应用工程师 / AI 全栈工程师

📱 188-2529-5496 | 📧 shuangquan_lee@163.com | 📍 广州/深圳/佛山/远程居家
#### 🔗 GitHub：https://github.com/Shqli-solo | https://github.com/percyli4718

## 核心优势

**10 年架构与后端经验 | 近 4 年聚焦 LLM 应用、RAG、Multi-Agent 工程化落地 | 同时具备 TOGAF 企业架构、AIoT 场景集成、高并发底层能力 | 16 人团队管理经验**

- **企业级 RAG 落地经验**：主导 GraphRAG 混合检索架构落地，复杂场景问答准确率 82%→95%，人工复核工作量减少 70%，构建 85 万+实体、420 万+关系的知识图谱，支撑复杂场景推理
- **Multi-Agent 编排能力**：基于 LangGraph 状态机构建多 Agent 协同网络，事故响应时间 45min→8min，决策准确率 96%
- **Harness Engineering 实践**：深入 Anthropic/OpenAI/LangChain 官方 Harness 设计模式，在生产系统中落地 Context Delivery 分层治理、Tool Interface 统一 Schema、Planning Artifacts 计划驱动、Permissions 最小权限、Memory 持久化、Verification 多层验证沙箱、Agent Loop 状态机编排，Token 消耗降低 40%，首 Token 延迟降低 35%
- **模型定制能力**：围绕规范化回答、安全合规、行业术语和风险分级，具备指令微调/轻量微调场景建设能力
- **LLMOps 工程化能力**：从 0 到 1 搭建 LLMOps 体系，落地 Ragas 自动化评估、LangFuse 链路追踪、Prompt 版本管理，AI 服务部署效率提升 300%（2 天→4 小时）
- **企业架构能力**：在广汽研 EHS 项目中使用 TOGAF + DDD，从业务架构、数据架构、应用架构、技术架构到系统落地形成闭环
- **多模态 AI 应用能力**：文本侧具备 RAG/Agent 实战；图像与视频侧具备视觉模型、摄像头视频接入和结构化事件抽取能力；音频侧具备 ASR 转写方案设计与工程接入认知
- **4 高架构实战**：佰仟金融信贷核心系统具备高并发、高可用、可扩展、高性能架构经验，服务 2000 万+用户、20 万+商户，峰值 QPS 6000-8000，全链路千万级请求规模
- **AI 全栈交付能力**：可独立完成 AI 应用从前端管理台、后端 API、模型集成、部署上线到评估回放的端到端交付
- **AI 工具提效实践**：探索 AI 编程工作流，Claude Code+Codex+自研 Agent，编码效率提升 3 倍，GitHub 持续输出开源项目
- **团队管理经验**：主导 16 人核心团队（最高 30 人含外包），包括后端 6 人、前端 3 人、测试 2 人、算法 1 人、顾问 4 人，负责技术选型、任务分配、代码评审与人才培养

---

## 核心技能

**编程语言**：Java / Python / TypeScript / SQL（10 年生产使用）
**AI 应用框架**：LangChain / LangGraph / Function Calling / Tool Calling / Prompt Engineering / MCP（生产落地）
**RAG / 检索增强**：Hybrid Search / BGE-Reranker / GraphRAG / Chunking（生产落地）
**向量/图数据库**：Milvus / Qdrant / Neo4j（800 万+向量索引，420 万+图谱关系）
**大模型集成**：Claude / Qwen / GPT-4 API / YOLO（多模型路由与集成）
**LLMOps/Evals**：Ragas / LangFuse / Prompt 版本管理 / Token 成本治理（生产级落地）
**Harness Engineering**：Context Delivery / Tool Interface / Planning Artifacts / Permissions / Memory / Verification / Agent Loop（工程化实践）
**后端架构**：Spring Cloud / gRPC / Redis / RocketMQ / MySQL（全链路千万级 QPS，亿级数据）
**前端开发**：React 18 / TypeScript / Ant Design（独立交付）
**云原生**：Kubernetes / Docker / Istio / Helm（8 个微服务容器化生产部署）
**团队管理**：技术选型 / 任务分配 / 代码评审 / 人才培养 / 敏捷开发（16 人团队）

---

## 工作经历

### 独立技术顾问 / 一人公司 OPC 实践 | 广佛 2025.04 - 至今

**定位**：空窗期探索"AI Native + 一人公司"模式。深入研究 Anthropic/OpenAI/LangChain 官方 Harness Engineering 设计模式，将其工程化归纳为可复用的生产级框架；同时通过 OPC 模式为中小企业提供 AI 自动化服务，验证 Harness 设计在真实业务场景中的有效性。

**Harness Engineering 系统化实践**：

基于 Anthropic 官方 Effective Harnesses、Effective Context Engineering、Building Effective Agents 系列文章，以及 OpenAI Harness Engineering 白皮书，我系统归纳并落地了七大组件的工程化实现：

**1. Context Delivery — 分层上下文治理**

设计 L0/L1/L2 三层上下文交付体系。L0 项目全局上下文（CLAUDE.md/AGENTS.md）每次会话自动加载；L1 模块上下文按任务类型动态裁剪；L2 完整上下文按需检索。在 OPC 项目中，企业微信客服场景仅加载客服相关工具与话术，不加载运维工具，Token 消耗降低 40%，首 Token 延迟降低 35%。

**2. Tool Interface — 统一工具 Schema**

设计 50+ 预置工具并统一输入输出 Schema，每个工具单一职责、类型明确、带超时与错误处理。新场景接入周期从 2 天缩短到 2 小时。避免"万能函数"反模式（Arsenal Pattern），每个工具名和参数名对 LLM 可理解。

**3. Planning Artifacts — 计划驱动执行**

采用 Anthropic 三 Agent Harness 架构（Planner → Generator → Evaluator），复杂任务先输出计划再执行。Planner 负责任务拆解与依赖分析，Generator 负责具体执行，Evaluator 负责质量验证。任务拆解准确率 96%，死循环/状态污染归零。

**4. Permissions — 最小权限控制**

按渠道/角色/任务粒度设置读写执行权限。客服 Agent 仅能读取知识库和发送消息，不能访问数据库或执行系统命令。生产环境采用"默认拒绝 + 显式授权"策略，防止 Agent 越权操作。

**5. Memory — 持久化记忆系统**

设计短期/中期/长期三级记忆。短期记忆存储当前对话上下文；中期记忆存储任务计划与设计决策，写入 AGENTS.md 实现跨会话持久化；长期记忆存储项目知识库与历史失败案例，通过 SQLite 外部存储。跨会话一致性提升 80%。

**6. Verification & Sandboxing — 多层验证沙箱**

建立六层验证体系：语法检查 → 类型检查 → 单元测试 → 集成测试 → 端到端测试 → LLM-as-Judge 评估。OPC 项目中，每个 Agent 输出必须通过 Ragas Faithfulness > 0.9 的上线红线，不达标自动降级到人工处理。

**7. Agent Loop — 状态机编排**

基于 LangGraph 实现 Planner→Executor→Reviewer 三层状态机编排，定义 6 种状态（待处理→感知中→决策中→执行中→已完成→已关闭），禁止越级跳转。Supervisor 独立监管，异常状态立即中断。决策准确率 96%。

**OPC 业务成果**：

- 服务 **5 家中小企业**，落地企业微信/钉钉/飞书消息机器人矩阵（客服/运维/销售场景）
- 客户人力成本平均降低 **50%**，运营效率提升 **3 倍**
- 单人完成需求分析→编码→测试→部署全流程，AI 工具辅助下交付效率提升约 **3 倍**

**反模式识别与规避**：

在实践中总结了四大 Harness 反模式：Soft Constraints（软约束——用建议代替强制，Agent 选择性忽略）、Arsenal Pattern（武器库——工具过多导致选择困难）、Blind Retry（盲目重试——不分析失败原因直接重试）、Bureaucracy（官僚主义——过度验证导致性能下降）。针对每种反模式设计了对应的规避策略。

**技术关键词**：`Harness Engineering` `Context Engineering` `AI Agent` `OpenClaw` `LangGraph` `RAG` `AGENTS.md` `CLAUDE.md` `Hooks` `Sub-agent` `Ragas` `LLMOps` `企业微信` `钉钉` `飞书`

---

### 美的集团·美云智数 | 资深后端工程师（技术负责人） 2023.12 - 2025.03

**外派项目**：广汽集团企业级 AI 智能安保决策中台 EHS（日均活跃 1000+，月均请求 30 万+），作为 AIoT 场景项目，同时解决 AI 系统的准确性、性能、稳定性、规范性与上线质量问题

**核心职责**：总体架构设计、技术标准制定、AI 服务基础设施建设、团队管理（16 人核心团队，最高 30 人含外包）

**团队构成与职责**：
- **后端组 6 人**：负责 Java 微服务与 Python AI 服务开发
- **前端组 3 人**：负责 React 管理后台与移动端
- **测试组 2 人**：负责自动化测试与质量门禁
- **算法组 1 人**：负责模型微调与 RAG 效果优化
- **顾问组 4 人**：负责 EHS 业务规则与专家知识库建设
- **外包人员**：高峰期补充至 30 人，负责非核心模块开发

**核心成果**：

- **GraphRAG 知识引擎**：设计 BM25(ES) + 向量检索(Milvus) + 图谱检索(Neo4j) 三路召回架构，处理 **12 万+文档、800 万+文本块**，结合 BGE-Reranker 后复杂场景问答准确率 **82%→95%**，人工复核工作量减少 **70%**
- **Multi-Agent 协同网络**：基于 LangGraph 状态机设计"风险感知→预案检索→路径规划→资源调度"四级 Agent，引入 Supervisor 监管机制，事故响应时间 **45min→8min**，决策准确率 **96%**
- **推理性能优化**：采用 vLLM + PageAttention + Int4 量化重构推理服务，4 台 A10 GPU 支撑 **100+ QPS**，并发吞吐提升 3 倍，**P99 延迟 2.5s→800ms**，显存占用降低 **60%**
- **LLMOps 评估体系**：从 0 到 1 搭建 LLMOps 体系，引入 Ragas 自动化评估（Faithfulness/Recall/Answer Relevance），建立 `Faithfulness > 0.9` 上线红线；LangFuse 全链路追踪，Prompt 版本管理纳管 5+ 模型；部署效率提升 **300%**（2 天→4 小时）
- 围绕 EHS 场景的 **规范化回答、安全合规、行业术语、风险分级** 需求，推动 Qwen 类模型的指令微调/轻量微调场景建设，使回答风格、字段结构和处置建议更贴近企业规范
- **年度规避潜在损失 1500 万+**，获美的集团技术创新奖

**TOGAF + DDD 架构实践**：
- 业务架构：梳理 EHS 事故处理闭环，抽象风险感知、预案检索、资源调度、应急处置等关键能力
- 数据架构：统一规划制度文档、应急预案、设备台账、风险实体、摄像头事件、结构化告警数据
- 应用架构：拆分知识引擎、视觉事件解析、Agent 编排、模型服务、管理后台、评估回放等模块
- 技术架构：落地 Java 微服务 + Python AI 服务 + Istio + Kubernetes 异构系统架构
- DDD 落地：以 Bounded Context 划分知识检索、事件处置、资源调度、通知联动等子域

**多模态 AIoT 落地**：
- **文本**：制度规范、预案文档、设备台账、历史事件报告作为 RAG 主体知识源
- **图片**：现场抓拍图、告警截图，巡检图片进入视觉模型或 OCR/Caption 流程，提取结构化描述后回灌检索链路
- **视频**：摄像头视频按关键帧/事件片段切分，经视觉模型抽取场景标签、目标状态与事件摘要，作为 Agent 外部观测输入
- **音频**：对讲录音、报警电话、语音播报可经 ASR 转写后进入文本链路（可扩展输入）

**模型定制与合规治理**
- **微调目标**：提升回答规范性、术语一致性、风险级别表达和处置步骤结构化输出能力
- **适用方案**：以 Qwen 类开源模型为主，采用 SFT / LoRA / QLoRA 等轻量方式，适配企业成本与迭代节奏
- **样本来源**：制度规范、标准预案、专家修订答案、历史处置记录、人工标注风险分级与结构化模板
- **合规约束**：通过提示词约束、样本清洗、Ragas 评估、上线门禁与人工抽检，保证回答不越权、不乱答、可追溯

**技术关键词**：`AIoT` `TOGAF` `DDD` `Bounded Context` `GraphRAG` `Hybrid Search` `BGE-Reranker` `LangGraph` `AI Agent` `SFT` `LoRA` `QLoRA` `Image` `Video` `ASR` `Ragas` `LangFuse` `Istio` `Kubernetes` `vLLM`

---

### 碧桂园·博智林机器人 | 高级后端工程师（AI 转型起点） 2022.07 - 2023.11

**BIM 数据中台 + 智能地坪机器人**（AI 转型起点）
- BIM 中台：DDD+CQRS+ES 索引优化，3.5 亿+构件数据，查询 3s→400ms，峰值 500+ QPS
- 具身机器人：YOLOv7+DeepLabv3+SLAM+路径规划，施工效率提升 3 倍，50 万+㎡
- 这是我 AI 转型的第一个项目，首次在生产环境集成 AI 算法（视觉+SLAM+路径规划）

**技术关键词**：`DDD` `CQRS` `Elasticsearch` `YOLOv7` `SLAM` `路径规划`

---

### 其他工作经历

- **云物业 SaaS | 架构负责人（远程）** 2020.11 - 2022.01：DDD 微服务拆分 + CQRS 架构，系统响应 1.2s→400ms，客户续约率 68%→85%
- **中保车服 | 技术经理** 2018.06 - 2020.05：Spring Cloud 微服务拆分 + Redis 缓存 + 读写分离，TPS 800→8000（10 倍提升）
- **佰仟金融 | 技术组长** 2014.08-2018.05：信贷核心系统（2000 万+用户，峰值 QPS 6000-8000），参与高并发架构演进（Nginx+Redis Cluster+RocketMQ+分库分表），可用性 99.99%（全年宕机<53 分钟），完成 4 库 16 表→8 库 32 表零停机扩容，接口 RT 1.2s→300ms

---

## 教育背景

**广东海洋大学** | 计算机科学与技术 | 本科 | 2010.09-2014.06
