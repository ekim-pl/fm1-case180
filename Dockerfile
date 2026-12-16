FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    QT_QPA_PLATFORM=offscreen

RUN apt-get update \
    && apt-get install -y --no-install-recommends openscad \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --create-home --user-group case180

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY LICENSE README.md profile.json start ./
COPY branding/ branding/
COPY designs/ designs/
COPY src/ src/
COPY web/ web/

USER case180
EXPOSE 18767
CMD ["./start", "--host", "0.0.0.0"]
