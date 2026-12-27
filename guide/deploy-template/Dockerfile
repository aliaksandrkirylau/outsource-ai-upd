# The example for Python with uv. Another stack: its own official slim image; keep the user, /data and the port.
FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PATH=/app/.venv/bin:$PATH
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src src
# A new volume takes over the owner of /data.
RUN useradd --uid 10001 --no-create-home app && install -d -o app -g app /data
USER app
EXPOSE 8000
CMD ["python", "-m", "src"]
