FROM python:3.12-slim AS build

WORKDIR /build
COPY pyproject.toml .
COPY src ./src
RUN python -m pip install --no-cache-dir --upgrade pip==26.3.1 \
    && python -m pip wheel --no-cache-dir --wheel-dir /wheels .

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN groupadd --gid 3000 peeler \
    && useradd --uid 3000 --gid 3000 --create-home --shell /usr/sbin/nologin peeler \
    && mkdir -p /app /vaults /data /backups /run/secrets \
    && chown -R peeler:peeler /app /vaults /data /backups

COPY --from=build /wheels /wheels
RUN python -m pip install --no-cache-dir /wheels/*.whl \
    && rm -rf /wheels

COPY --chown=peeler:peeler src /app/src
COPY --chown=peeler:peeler docker/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

WORKDIR /app
USER peeler
EXPOSE 8787

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8787/health', timeout=3)" || exit 1

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
