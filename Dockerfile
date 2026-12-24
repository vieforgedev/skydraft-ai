FROM python:3.12-slim

WORKDIR /app
COPY core ./core
COPY data ./data
COPY web ./web
COPY server.py LICENSE README.md ./

ENV HOST=0.0.0.0
ENV PORT=8099
ENV SKYDRAFT_DB_PATH=/tmp/skydraft_war_room.db

EXPOSE 8099

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8099/health', timeout=3)" || exit 1

CMD ["python", "server.py", "--host", "0.0.0.0", "--port", "8099"]
