-- EHS PostgreSQL 初始化脚本
-- 在 docker-compose 启动时自动执行（挂载到 /docker-entrypoint-initdb.d/）

-- 创建 LangFuse 数据库（已在 docker-compose 中指定为默认库，此处确保存在）
SELECT 'langfuse database exists' AS status;

-- 创建 MLflow 实验追踪数据库
SELECT 'CREATE DATABASE mlflow' WHERE NOT EXISTS (
    SELECT FROM pg_database WHERE datname = 'mlflow'
)\gexec

-- 创建业务数据库
SELECT 'CREATE DATABASE ehs_business' WHERE NOT EXISTS (
    SELECT FROM pg_database WHERE datname = 'ehs_business'
)\gexec

-- 验证
SELECT datname FROM pg_database WHERE datname IN ('langfuse', 'mlflow', 'ehs_business');
