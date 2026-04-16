# EHS Java Backend Service - Multi-stage build

# ============ 构建阶段 ============
FROM maven:3.9-eclipse-temurin-21 AS builder

WORKDIR /app

# 配置 Maven 使用阿里云镜像，依赖存储到 /data/maven（SDB 数据盘）
RUN mkdir -p /data/maven && \
    echo '<settings><mirrors><mirror><id>aliyun</id><mirrorOf>central</mirrorOf><url>https://maven.aliyun.com/repository/central</url></mirror></mirrors></settings>' > /data/maven/settings.xml

# 复制 Maven 配置和依赖（使用 /data/maven 作为仓库）
COPY pom.xml .
RUN mvn dependency:go-offline -B -s /data/maven/settings.xml -Dmaven.repo.local=/data/maven || true

# Copy source code and build
COPY src/ ./src/

# Force rebuild of Maven package step
RUN echo "Building with all source files..." && \
    ls -la /app/src/main/java/com/ehs/infrastructure/gateway/ && \
    mvn clean package -DskipTests -B -s /data/maven/settings.xml -Dmaven.repo.local=/data/maven

# ============ 运行阶段 ============
FROM eclipse-temurin:21-jre-alpine AS runtime

WORKDIR /app

# 从构建阶段复制构建好的 JAR
COPY --from=builder /app/target/ehs-backend-0.1.0.jar ./app.jar

# 创建非 root 用户
RUN addgroup -S appgroup && adduser -S appuser -G appgroup && \
    chown -R appuser:appgroup /app
USER appuser

EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD wget -q --spider http://localhost:8080/actuator/health || exit 1

CMD ["java", "-jar", "app.jar"]
