FROM python:3.13-slim-trixie
COPY security-prune.py /tmp/security-prune.py
# Apply available distribution security updates; fail the build if critical fixes are absent.
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && dpkg --compare-versions "$(dpkg-query -W -f='${Version}' zlib1g)" ge '1:1.3.dfsg+really1.3.1-1+deb13u1' \
    && dpkg --compare-versions "$(dpkg-query -W -f='${Version}' libsqlite3-0)" ge '3.46.1-7+deb13u2' \
    && python /tmp/security-prune.py \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
RUN python -c "import duckdb; duckdb.connect().execute('INSTALL httpfs')"
COPY app/ /app/
ENV DATA_DIR=/data PYTHONUNBUFFERED=1
# Build tooling is not required at runtime; remove vendored libraries and bootstrap wheels.
RUN python -m pip check && \
    python -m pip uninstall -y pip && \
    python -c "import pathlib, sysconfig, shutil; shutil.rmtree(pathlib.Path(sysconfig.get_path('stdlib')) / 'ensurepip', ignore_errors=True)"
EXPOSE 8099 8100
CMD ["python", "server.py"]
