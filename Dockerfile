# Estagio 1 -- build do frontend (Vite + TypeScript)
# Node 22 (nao a tag 20.11 recomendada na constituicao): Vite 8 usa rolldown,
# que importa "styleText" de node:util -- disponivel a partir do Node 20.19.
FROM node:22.14.0-alpine3.21 AS frontend-builder
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Estagio 2 -- dependencias Python isoladas com uv
FROM python:3.12.12-slim-bookworm AS backend-builder
COPY --from=ghcr.io/astral-sh/uv:0.5.11 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /build
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/src ./src
RUN uv sync --frozen --no-dev

# Estagio 3 -- runtime
# Patch 3.12.12 (nao a 3.12.3 recomendada na constituicao): a 3.12.3 carrega
# debian 12.5 com 10 CVEs CRITICAL corrigiveis, que a constituicao obriga sanar.
FROM python:3.12.12-slim-bookworm AS runtime
ENV TZ=America/Sao_Paulo \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    COCKPIT_HOST=0.0.0.0 \
    COCKPIT_PORT=8787

WORKDIR /app

# A imagem base traz pacotes de sistema com CVEs CRITICAL ja corrigidas no
# repositorio Debian. A constituicao obriga sanar CRITICAL com fix disponivel.
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade \
        openssl libssl3 libgnutls30 \
        libkrb5-3 libk5crypto3 libkrb5support0 libgssapi-krb5-2 \
        libcap2 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --system --gid 1001 appgroup \
    && useradd --system --uid 1001 --gid appgroup --no-create-home appuser

COPY --from=backend-builder /opt/venv /opt/venv
COPY --from=backend-builder /build/src /app/src

# setuptools/wheel/pip nao sao usados em runtime e carregam CVEs conhecidos.
RUN rm -rf /opt/venv/lib/python3.12/site-packages/setuptools* \
    /opt/venv/lib/python3.12/site-packages/pkg_resources* \
    /opt/venv/lib/python3.12/site-packages/wheel* \
    /opt/venv/lib/python3.12/site-packages/pip*
COPY --from=frontend-builder /build/dist /app/src/claude_cockpit/static

# O volume nomeado herda dono deste diretorio na primeira montagem; sem isso o
# container (uid 1001) nao consegue escrever a lixeira nem as contas.
RUN mkdir -p /var/lib/cockpit/trash \
    && chown -R appuser:appgroup /app /opt/venv /var/lib/cockpit

USER appuser

EXPOSE 8787

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8787/health', timeout=3).status == 200 else 1)"]

ENTRYPOINT ["python", "-m", "uvicorn", "claude_cockpit.web.app:app", "--host", "0.0.0.0", "--port", "8787", "--app-dir", "/app/src"]
