package com.ehs;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * EHS 智能安保决策中台后端服务
 *
 * 技术栈：
 * - Java 21
 * - Spring Boot 3.2
 * - Spring Cloud 2023.0.0
 * - gRPC（Python AI 服务通信）
 */
@SpringBootApplication
public class EhsApplication {

    public static void main(String[] args) {
        SpringApplication.run(EhsApplication.class, args);
    }
}
