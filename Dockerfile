# Multi-stage Dockerfile for AgentWorld (Unified 3D Office View + FastAPI Gateway)

# -------------------------------------------------------------
# Stage 1: Build 3D Office View Frontend
# -------------------------------------------------------------
FROM node:22-alpine AS frontend-builder
WORKDIR /app/frontend

COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build

# -------------------------------------------------------------
# Stage 2: Python Backend Runtime
# -------------------------------------------------------------
FROM python:3.12-slim AS runner
WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install backend dependencies
COPY backend/pyproject.toml backend/
WORKDIR /app/backend
RUN pip install --no-cache-dir .

# Copy backend source code and embedded scenarios
COPY backend/agentworld /app/backend/agentworld

# Copy compiled frontend static assets from Stage 1
COPY --from=frontend-builder /app/frontend/dist /app/frontend_dist
ENV AGENTWORLD_FRONTEND_DIST=/app/frontend_dist
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

# Run FastAPI Gateway with built 3D Office View served at /
CMD ["uvicorn", "agentworld.agent_gateway.api:gateway_app", "--host", "0.0.0.0", "--port", "8000"]
