FROM python:3.12-slim
WORKDIR /app
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements.txt
ARG WITH_PILOT=0
RUN if [ "$WITH_PILOT" = "1" ]; then pip install --no-cache-dir -r requirements-pilot.txt; fi
COPY *.py ./
COPY schema.sql ./
COPY web ./web
COPY examples ./examples
ENV APP_DATA=/data PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python","-m","uvicorn","server:app","--host","0.0.0.0","--port","8080","--no-server-header"]
