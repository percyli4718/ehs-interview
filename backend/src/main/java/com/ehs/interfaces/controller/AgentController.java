package com.ehs.interfaces.controller;

import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.http.ResponseEntity;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.web.client.RestClient;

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
    private static final String AI_SERVICE_URL = System.getenv("AI_SERVICE_URL") != null
            ? System.getenv("AI_SERVICE_URL")
            : "http://ai-service:8000";

    private final RestClient restClient;

    public AgentController() {
        this.restClient = RestClient.builder()
                .baseUrl(AI_SERVICE_URL)
                .build();
    }

    /**
     * 四级 Agent 决策接口
     * 代理调用 Python AI 服务
     */
    @PostMapping("/decide")
    public ResponseEntity<Map<String, Object>> decide(@RequestBody Map<String, Object> request) {
        logger.info("收到 Agent 决策请求：{}", request);

        try {
            // 使用同步 REST 客户端调用 Python AI 服务
            Map<String, Object> response = restClient.post()
                    .uri("/api/agent/decide")
                    .body(request)
                    .retrieve()
                    .body(Map.class);

            logger.info("Python AI 服务响应：{}", response);
            return ResponseEntity.ok(response);

        } catch (Exception e) {
            logger.error("调用 Python AI 服务失败：{}", e.getMessage(), e);
            return createErrorResponse("AI 服务调用失败：" + e.getMessage());
        }
    }

    private ResponseEntity<Map<String, Object>> createErrorResponse(String message) {
        Map<String, Object> error = new HashMap<>();
        error.put("status", "error");
        error.put("message", message);
        error.put("task_id", "task-" + System.currentTimeMillis());
        return ResponseEntity.ok(error);
    }
}
