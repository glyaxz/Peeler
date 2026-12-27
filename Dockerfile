FROM golang:1.26.0-bookworm AS ap-build

ARG AP_COMMIT=e690795d17446ddabe348f890c130a2280900430

RUN apt-get update \
    && apt-get install -y --no-install-recommends git build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src/ap
RUN git init \
    && git remote add origin https://github.com/hpidcock/ap.git \
    && git fetch --depth 1 origin "$AP_COMMIT" \
    && git checkout --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = "$AP_COMMIT"

COPY docker/ap-export/main.go /src/ap/cmd/peeler-ap-export/main.go
COPY docker/ap-export/main_test.go /src/ap/cmd/peeler-ap-export/main_test.go
RUN mkdir -p /out \
    && go test ./cmd/peeler-ap-export \
    && go build -trimpath -buildvcs=false -o /out/ap ./cmd/ap \
    && go build -trimpath -buildvcs=false -o /out/peeler-ap-export ./cmd/peeler-ap-export \
    && go list -deps -f '{{if .Module}}{{.Module.Path}}|{{.Module.Dir}}{{end}}' ./cmd/ap ./cmd/peeler-ap-export | sort -u > /tmp/ap-modules \
    && : > /out/ap-dependency-licenses.txt \
    && while IFS='|' read -r module dir; do \
        [ -n "$module" ] || continue; \
        [ "$module" != "github.com/hpidcock/ap" ] || continue; \
        found=0; \
        for license in "$dir"/LICENSE* "$dir"/COPYING* "$dir"/NOTICE*; do \
            [ -f "$license" ] || continue; \
            found=1; \
            printf '\n===== %s (%s) =====\n' "$module" "$(basename "$license")" >> /out/ap-dependency-licenses.txt; \
            cat "$license" >> /out/ap-dependency-licenses.txt; \
            printf '\n' >> /out/ap-dependency-licenses.txt; \
        done; \
        [ "$found" -eq 1 ] || { echo "missing license file for $module" >&2; exit 1; }; \
    done < /tmp/ap-modules \
    && git archive --format=tar.gz --output /out/ap-source.tar.gz "$AP_COMMIT" \
    && cp LICENSE.md /out/ap-LICENSE.md \
    && cp internal/anisette/local/COPYING-LGPLv2 /out/ap-LGPLv2.txt

FROM python:3.12-slim-bookworm AS build

WORKDIR /build
COPY pyproject.toml .
COPY src ./src
RUN python -m pip install --no-cache-dir --upgrade pip==26.3.1 \
    && python -m pip wheel --no-cache-dir --wheel-dir /wheels .

FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    XDG_CONFIG_HOME=/apple-config \
    AP_NO_KEYRING=1

RUN groupadd --gid 3000 peeler \
    && useradd --uid 3000 --gid 3000 --create-home --shell /usr/sbin/nologin peeler \
    && mkdir -p /app /vaults /data /backups /run/secrets /apple-config \
    && chown -R peeler:peeler /app /vaults /data /backups /apple-config

COPY --from=ap-build /out/ap /usr/local/bin/ap
COPY --from=ap-build /out/peeler-ap-export /usr/local/bin/peeler-ap-export
COPY --from=ap-build /out/ap-source.tar.gz /usr/share/src/peeler/ap-source.tar.gz
COPY --from=ap-build /out/ap-LICENSE.md /usr/share/licenses/peeler/ap-LICENSE.md
COPY --from=ap-build /out/ap-LGPLv2.txt /usr/share/licenses/peeler/ap-LGPLv2.txt
COPY --from=ap-build /out/ap-dependency-licenses.txt /usr/share/licenses/peeler/ap-dependency-licenses.txt
COPY docker/ap-export/main.go /usr/share/src/peeler/ap-export/main.go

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
