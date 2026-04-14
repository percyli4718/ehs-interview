package com.ehs.interfaces.controller;

import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.http.ResponseEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.List;
import java.util.Map;
import java.util.HashMap;

/**
 * Agent 决策 Controller
 * 对接 Python AI 服务的四级 Agent 决策 API
 */
@RestController
@RequestMapping("/api/agent")
public class AgentController {

    private static final Logger logger = LoggerFactory.getLogger(AgentController.class);
    private static final String AI_SERVICE_URL = "http://localhost:8000";

    /**
     * 四级 Agent 决策接口
     * 代理调用 Python AI 服务
     */
    @PostMapping("/decide")
    public ResponseEntity<Map<String, Object>> decide(@RequestBody Map<String, Object> request) {
        logger.info("收到 Agent 决策请求：{}", request);

        // 临时返回模拟数据（后续用 WebClient 调用 Python 服务）
        Map<String, Object> response = new HashMap<>();
        response.put("task_id", "task-" + System.currentTimeMillis());
        response.put("status", "completed");
        response.put("messages", List.of(
            "🔍 风险感知：fire (II 级)",
            "📋 预案检索：找到 5 条相关预案",
            "🗺️ 路径规划：已计算 4 个疏散点",
            "🚑 资源调度：已生成 4 项资源清单"
        ));
        response.put("incident_type", "fire");
        response.put("incident_level", "II");

        // 预案检索结果
        response.put("retrieved_plans", List.of(
            Map.of("id", "plan-1", "content", "重大火灾应急预案", "score", 0.95, "source", "es"),
            Map.of("id", "plan-2", "content", "省级应急响应预案", "score", 0.88, "source", "milvus"),
            Map.of("id", "plan-3", "content", "大型泡沫消防车调度预案", "score", 0.82, "source", "neo4j")
        ));

        // 疏散路径
        response.put("evacuation_route", List.of(
            Map.of("id", "1", "name", "起点", "type", "start"),
            Map.of("id", "2", "name", "安全通道 A", "type", "corridor"),
            Map.of("id", "3", "name", "紧急出口 1", "type", "exit"),
            Map.of("id", "4", "name", "集合点", "type", "assembly")
        ));

        // 资源调度清单
        response.put("resources", List.of(
            Map.of("type", "vehicle", "name", "泡沫消防车", "count", 2),
            Map.of("type", "vehicle", "name", "云梯车", "count", 1),
            Map.of("type", "personnel", "name", "消防员", "count", 10),
            Map.of("type", "medical", "name", "救护车", "count", 1)
        ));

        return ResponseEntity.ok(response);
    }
}
