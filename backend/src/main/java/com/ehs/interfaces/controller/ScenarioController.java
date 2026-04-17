package com.ehs.interfaces.controller;

import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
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
 * 场景演示 Controller
 * 对接 Python AI 服务的场景演示 API
 */
@RestController
@RequestMapping("/api/scenarios")
public class ScenarioController {

    private static final Logger logger = LoggerFactory.getLogger(ScenarioController.class);
    private static final String AI_SERVICE_URL = System.getenv("AI_SERVICE_URL") != null
            ? System.getenv("AI_SERVICE_URL")
            : "http://ai-service:8000";

    /**
     * 获取所有场景列表
     * 代理调用 Python AI 服务
     */
    @GetMapping
    public ResponseEntity<Map<String, Object>> getScenarios() {
        logger.info("获取场景列表");

        // 临时返回模拟数据（后续用 WebClient 调用 Python 服务）
        Map<String, Object> response = new HashMap<>();
        response.put("scenarios", List.of(
            Map.of("id", "fire-001", "name", "仓库火灾", "type", "fire"),
            Map.of("id", "gas-001", "name", "工厂气体泄漏", "type", "gas_leak"),
            Map.of("id", "chemical-001", "name", "实验室化学品泄漏", "type", "chemical"),
            Map.of("id", "equipment-001", "name", "电力设备故障", "type", "equipment")
        ));

        return ResponseEntity.ok(response);
    }

    /**
     * 获取指定场景详情
     */
    @GetMapping("/{scenarioId}")
    public ResponseEntity<Map<String, Object>> getScenario(@PathVariable String scenarioId) {
        logger.info("获取场景详情：{}", scenarioId);

        // 临时返回模拟数据
        Map<String, Object> scenario = new HashMap<>();
        scenario.put("scenario_id", scenarioId);
        scenario.put("scenario_name", "演示场景");
        scenario.put("incident_type", "fire");
        scenario.put("incident_level", "II");
        scenario.put("location", Map.of("x", 100.0, "y", 200.0, "z", 0.0));
        scenario.put("sensor_data", Map.of(
            "temperature", 75.5,
            "smoke", 0.85,
            "gas", 0.12,
            "humidity", 35.0,
            "pressure", 101.3,
            "timestamp", System.currentTimeMillis()
        ));
        scenario.put("description", "演示场景描述");

        return ResponseEntity.ok(scenario);
    }

    /**
     * 生成随机场景
     */
    @PostMapping("/random")
    public ResponseEntity<Map<String, Object>> generateRandomScenario() {
        logger.info("生成随机场景");

        Map<String, Object> scenario = new HashMap<>();
        scenario.put("scenario_id", "random-" + System.currentTimeMillis());
        scenario.put("scenario_name", "随机场景");
        scenario.put("incident_type", "fire");
        scenario.put("incident_level", "II");
        scenario.put("sensor_data", Map.of(
            "temperature", 75.5,
            "smoke", 0.85,
            "gas", 0.12
        ));

        return ResponseEntity.ok(scenario);
    }
}
