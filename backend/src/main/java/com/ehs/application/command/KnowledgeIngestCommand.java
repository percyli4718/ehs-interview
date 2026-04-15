package com.ehs.application.command;

/**
 * 知识检索 Command - 应用层输入
 *
 * COLA Command: 写操作命令
 */
public class KnowledgeIngestCommand {
    private final String title;
    private final String content;
    private final String type;  // POLICY, EMERGENCY_PLAN, EQUIPMENT, INCIDENT_REPORT

    public KnowledgeIngestCommand(String title, String content, String type) {
        this.title = title;
        this.content = content;
        this.type = type;
    }

    public String title() { return title; }
    public String content() { return content; }
    public String type() { return type; }
}
