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
  CMD python -c "import os, urllib.request; p=os.environ.get('PORT','8099'); urllib.request.urlopen(f'http://127.0.0.1:{p}/health', timeout=3)" || exit 1

CMD ["sh", "-c", "python server.py --host 0.0.0.0 --port ${PORT:-8099}"]
