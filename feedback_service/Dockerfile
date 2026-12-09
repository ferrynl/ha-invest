FROM python:3.13-alpine
RUN apk upgrade --no-cache && apk add --no-cache libstdc++ libgcc
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080 FEEDBACK_DATABASE=/data/relay.sqlite3
WORKDIR /app
COPY feedback_service/requirements.txt /app/requirements.txt
RUN apk add --no-cache --virtual .build-deps build-base rust cargo openssl-dev libffi-dev && \
    pip install --no-cache-dir -r requirements.txt && apk del .build-deps && \
    addgroup -g 10001 relay && adduser -D -H -u 10001 -G relay relay && \
    mkdir /data && chown relay:relay /data
COPY feedback_service/ /app/feedback_service/
# Build tooling is not required at runtime; remove vendored libraries and bootstrap wheels.
RUN python -m pip check && \
    python -m pip uninstall -y pip && \
    python -c "import pathlib, sysconfig, shutil; shutil.rmtree(pathlib.Path(sysconfig.get_path('stdlib')) / 'ensurepip', ignore_errors=True)"
USER 10001:10001
VOLUME ["/data"]
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2).read()"
CMD ["python", "-m", "feedback_service", "serve"]
