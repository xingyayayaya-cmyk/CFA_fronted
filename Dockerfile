# CFA 金融宝典 · 生产镜像
# 用法：docker compose up -d  （见 docker-compose.yml）
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# 先装依赖，利用镜像层缓存（依赖不变就不重装）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 再拷全部代码与数据
COPY . .

# FastAPI 一体服务端口
EXPOSE 8000

# 生产环境：绑定 0.0.0.0（允许容器外访问），关闭 --reload
CMD ["sh", "-c", "python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
