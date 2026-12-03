FROM python:3.13-bookworm@sha256:ee1a30c36c5cf43df939eb664489fb167e1bbe07cd884ea694054f6aff4dd9d9
ENV PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends less && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
RUN git init -q \
    && git remote add origin https://github.com/pallets/click.git \
    && git fetch -q --depth=1 origin cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
    && git -c advice.detachedHead=false checkout -q --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
RUN python -m pip install --no-cache-dir pytest==9.2.0 flit_core==3.12.0 \
    && python -m pip install --no-cache-dir --no-build-isolation --no-deps -e .

