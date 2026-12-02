# ============================================================
# Air-UP Dockerfile
# Multi-stage build: frontend (React) + backend (FastAPI)
# ============================================================

# ── Stage 1: Build React frontend ─────────────────────────
FROM node:20-alpine AS frontend-builder

WORKDIR /app/frontend
COPY frontend/package.json ./
RUN npm install --frozen-lockfile

COPY frontend/ ./
RUN npm run build

# ── Stage 2: Python backend ───────────────────────────────
FROM python:3.11-slim AS backend

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y \
    gcc libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend application
COPY backend/ ./backend/

# Copy built frontend into backend static directory
COPY --from=frontend-builder /app/frontend/dist ./backend/static/

# Create non-root user
RUN useradd -m -u 1001 airup && chown -R airup:airup /app
USER airup

WORKDIR /app/backend

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD curl -f http://localhost:8000/api/health || exit 1

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
