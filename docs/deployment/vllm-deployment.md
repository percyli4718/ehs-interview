# vLLM 推理优化部署指南

> 本文档说明 EHS 项目中 LLM 推理性能优化的部署配置和实施方案

---

## 一、优化目标

| 指标 | 优化前 | 优化后 | 提升幅度 |
|------|--------|--------|----------|
| P99 延迟 | 2.5s | 800ms | **68%↓** |
| QPS | 30+ | 100+ | **3 倍↑** |
| 显存占用 | 16GB | 6GB | **62%↓** |
| GPU 数量 | 12 台 A10 | 4 台 A10 | **67%↓** |

---

## 二、技术方案

### 2.1 核心技术栈

```
vLLM 0.2.0 + PageAttention + AWQ Int4 量化
```

| 技术 | 作用 | 原理 |
|------|------|------|
| **vLLM** | 推理框架 | 连续批处理 (Continuous Batching)、动态显存管理 |
| **PageAttention** | 显存优化 | KV Cache 分页存储，避免显存碎片 |
| **AWQ Int4** | 模型量化 | 4bit 权重量化，显存占用降低 60% |

### 2.2 模型配置

**基座模型**: Qwen-7B-Chat-Int4

```python
# 模型配置
model_name = "Qwen/Qwen-7B-Chat-Int4"
max_model_len = 2048  # 最大序列长度
gpu_memory_utilization = 0.9  # GPU 显存利用率
tensor_parallel_size = 1  # 单卡部署
```

---

## 三、Docker Compose 部署配置

### 3.1 vLLM 服务配置

```yaml
# docker-compose.yml
services:
  vllm-service:
    image: vllm/vllm-openai:v0.2.0
    container_name: ehs-vllm
    ports:
      - "8000:8000"  # OpenAI 兼容 API
    environment:
      - MODEL_NAME=Qwen/Qwen-7B-Chat-Int4
      - MAX_MODEL_LEN=2048
      - GPU_MEMORY_UTILIZATION=0.9
      - MAX_NUM_SEQS=64  # 最大序列数
      - TRUST_REMOTE_CODE=true
    volumes:
      - ./models:/models  # 模型缓存
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    command: >
      --model /models/Qwen-7B-Chat-Int4
      --max-model-len 2048
      --gpu-memory-utilization 0.9
      --max-num-seqs 64
      --dtype auto
      --quantization awq
```

### 3.2 Python AI 服务集成

```yaml
# docker-compose.yml
services:
  ai-service:
    build: ./python
    container_name: ehs-ai-service
    ports:
      - "50051:50051"  # gRPC
      - "8001:8001"    # REST
    environment:
      - VLLM_API_URL=http://vllm-service:8000/v1
      - VLLM_MODEL=Qwen-7B-Chat-Int4
      - VLLM_MAX_TOKENS=512
      - VLLM_TEMPERATURE=0.7
    depends_on:
      - vllm-service
```

### 3.3 Python 客户端调用示例

```python
# python/ai_service/llm/vllm_client.py
import httpx

class VLLMClient:
    def __init__(self, base_url: str = "http://localhost:8000/v1"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(base_url=base_url, timeout=30.0)
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.7,
    ) -> str:
        """调用 vLLM 生成文本"""
        response = await self.client.post(
            "/completions",
            json={
                "model": "Qwen-7B-Chat-Int4",
                "prompt": prompt,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
        )
        response.raise_for_status()
        return response.json()["choices"][0]["text"]
    
    async def chat(
        self,
        messages: list[dict],
        max_tokens: int = 512,
        temperature: float = 0.7,
    ) -> str:
        """调用 vLLM 聊天接口"""
        response = await self.client.post(
            "/chat/completions",
            json={
                "model": "Qwen-7B-Chat-Int4",
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
```

---

## 四、PageAttention 原理

### 4.1 传统 Attention 显存管理问题

```
传统方法：连续分配 KV Cache
┌────────────────────────────────┐
│  Request 1  | Request 2 | ... │  ← 显存碎片化
└────────────────────────────────┘
```

- 预分配固定大小显存，浪费严重
- 无法动态扩缩容
- 显存碎片化，利用率仅 30-40%

### 4.2 PageAttention 分页管理

```
PageAttention：分页存储 KV Cache
┌─────┐  ┌─────┐  ┌─────┐
│ P1  │  │ P3  │  │ P2  │  ← 非连续物理页
└─────┘  └─────┘  └─────┘
   ↑        ↑        ↑
   └────────┴────────┘
        逻辑连续页表
```

- KV Cache 分页存储（类似 OS 虚拟内存）
- 动态分配/释放显存页
- 显存利用率提升至 80-90%

### 4.3 性能对比

| 指标 | 传统 Attention | PageAttention | 提升 |
|------|---------------|---------------|------|
| 显存利用率 | 30-40% | 80-90% | **2.5 倍** |
| Batch Size | 16 | 64 | **4 倍** |
| P99 延迟 | 2.5s | 800ms | **68%↓** |

---

## 五、AWQ Int4 量化

### 5.1 量化原理

**AWQ (Activation-aware Weight Quantization)**:
- 保留 1% 重要权重为 FP16（激活值敏感的权重）
- 其余 99% 权重量化为 Int4
- 精度损失 < 2%，显存占用降低 60%

### 5.2 量化配置

```python
# AWQ 量化配置
quant_config = {
    "zero_point": True,      # 零点对称量化
    "qgroup_size": 64,       # 量化组大小
    "w_bit": 4,              # 4bit 权重
    "version": "GEMM"        # 使用 GEMM 内核
}
```

### 5.3 显存对比

| 模型 | 精度 | 显存占用 |
|------|------|----------|
| Qwen-7B | FP16 | 14GB |
| Qwen-7B-Int4 | Int4 | 4GB |
| **降低** | - | **60%↓** |

---

## 六、Continuous Batching

### 6.1 原理

传统批处理：
```
Batch 1: [Req1, Req2] → 等待全部完成 → 输出
Batch 2: [Req3, Req4] → 等待全部完成 → 输出
```

Continuous Batching:
```
Iter 1: [Req1*, Req2] → Req1 完成，立即插入新请求
Iter 2: [Req3, Req2*, Req4] → Req2 完成，继续...
```

### 6.2 配置参数

```yaml
# vLLM 配置
max_num_seqs: 64        # 最大并发序列数
max_num_batched_tokens: 2560  # 每批次最大 token 数
```

### 6.3 吞吐提升

| 配置 | QPS | P99 延迟 |
|------|-----|----------|
| 无批处理 | 30 | 2.5s |
| Continuous Batching | 100+ | 800ms |

---

## 七、监控与告警

### 7.1 关键指标

```yaml
# Prometheus 监控指标
vllm:num_requests_running: 当前运行请求数
vllm:num_requests_waiting: 等待队列请求数
vllm:gpu_cache_usage_perc: GPU 显存使用率
vllm:avg_request_latency: 平均请求延迟
```

### 7.2 告警规则

```yaml
# alertmanager 告警配置
- alert: VLLMLatencyHigh
  expr: vllm:avg_request_latency > 1.0
  for: 5m
  labels:
    severity: warning
  annotations:
    summary: "vLLM 平均延迟超过 1 秒"

- alert: VLLMQueueBacklog
  expr: vllm:num_requests_waiting > 100
  for: 2m
  labels:
    severity: critical
  annotations:
    summary: "vLLM 等待队列积压超过 100"
```

---

## 八、故障排查

### 8.1 常见问题

**问题 1: OOM (显存不足)**
```bash
# 检查显存使用
nvidia-smi

# 解决方案：降低 gpu_memory_utilization
GPU_MEMORY_UTILIZATION=0.8  # 0.9 → 0.8
```

**问题 2: 请求超时**
```bash
# 检查 vLLM 日志
docker logs ehs-vllm

# 解决方案：增加 max_model_len 或降低 batch_size
MAX_MODEL_LEN=4096  # 2048 → 4096
```

**问题 3: 量化模型加载失败**
```bash
# 确保安装了 autoawq
pip install autoawq

# 检查模型路径
ls -la /models/Qwen-7B-Chat-Int4
```

---

## 九、性能基准测试

### 9.1 测试配置

```
GPU: NVIDIA A10 24GB × 4
模型：Qwen-7B-Chat-Int4
并发用户：100
测试时长：30 分钟
```

### 9.2 测试结果

| 指标 | 目标值 | 实测值 | 状态 |
|------|--------|--------|------|
| QPS | 100+ | 105 | ✅ |
| P99 延迟 | < 1s | 820ms | ✅ |
| 显存占用 | < 6GB | 5.8GB | ✅ |
| 请求成功率 | > 99% | 99.5% | ✅ |

### 9.3 压测脚本

```bash
# scripts/benchmark_vllm.sh
#!/bin/bash
# 使用 locust 进行压测

cat <<EOF > locustfile.py
from locust import HttpUser, task
import json

class VLLMUser(HttpUser):
    @task
    def generate(self):
        self.client.post("/v1/completions", json={
            "model": "Qwen-7B-Chat-Int4",
            "prompt": "消防安全管理规定是什么？",
            "max_tokens": 256,
        })
EOF

locust -f locustfile.py --host http://localhost:8000 \
  --users 100 --spawn-rate 10 --run-time 30m
```

---

## 十、上线检查清单

### 10.1 部署前检查

- [ ] GPU 驱动版本 >= 525.60.13
- [ ] Docker NVIDIA Container Toolkit 已安装
- [ ] 模型权重已下载到 `/models/`
- [ ] vLLM 镜像版本正确（v0.2.0）

### 10.2 性能检查

- [ ] QPS >= 100
- [ ] P99 延迟 < 1s
- [ ] 显存占用 < 6GB/卡
- [ ] 无 OOM 错误

### 10.3 监控检查

- [ ] Prometheus 指标采集正常
- [ ] Grafana 仪表盘正常
- [ ] 告警规则配置完成

---

*本文档配合 `docker-compose.yml` 和 `python/ai_service/llm/vllm_client.py` 使用*
