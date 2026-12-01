FROM python:3.12-slim-bookworm AS builder
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 CMAKE_BUILD_PARALLEL_LEVEL=2
RUN apt-get update && apt-get install -y --no-install-recommends cmake build-essential libopenblas-dev liblapack-dev libpq-dev pkg-config && rm -rf /var/lib/apt/lists/*
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt /tmp/requirements.txt
RUN pip install --upgrade pip setuptools wheel && pip install numpy==2.5.5 && pip install --no-build-isolation --no-binary=dlib dlib==20.0.1 && pip install -r /tmp/requirements.txt && pip check
FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
RUN apt-get update && apt-get install -y --no-install-recommends libopenblas0 liblapack3 libgomp1 libpq5 && rm -rf /var/lib/apt/lists/* && groupadd --gid 10001 vvs && useradd --uid 10001 --gid vvs --create-home vvs
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY --chown=vvs:vvs . /app
RUN python tools/check_face_runtime.py
RUN mkdir -p /app/media /app/staticfiles && chown -R vvs:vvs /app/media /app/staticfiles && chmod +x /app/docker/entrypoint.sh
USER vvs
EXPOSE 8000
ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["gunicorn","vvs_project.wsgi:application","--bind","0.0.0.0:8000","--workers","2","--threads","1","--timeout","120","--access-logfile","-","--error-logfile","-"]
