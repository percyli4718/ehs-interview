package com.ehs.interfaces.dto;

import java.time.Instant;

/**
 * 文档 DTO - 用户接口层数据传输对象
 *
 * COLA DTO: 前后端数据传输
 */
public record DocumentDTO(
        String id,
        String title,
        String content,
        String type,
        int chunkCount,
        Instant createdAt
) {}
