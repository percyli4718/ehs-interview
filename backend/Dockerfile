# EHS Java Backend Service
FROM eclipse-temurin:17-jdk-alpine

WORKDIR /app

# Copy Maven pom and download dependencies
COPY pom.xml .
RUN mvn dependency:go-offline -B || true

# Copy source code and build
COPY src/ ./src/
RUN mvn clean package -DskipTests -B

# Expose port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD wget -q --spider http://localhost:8080/actuator/health || exit 1

# Run the application
CMD ["java", "-jar", "target/ehs-backend-0.1.0.jar"]
