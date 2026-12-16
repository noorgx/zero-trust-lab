FROM python:3.13-alpine
RUN pip install --no-cache-dir "psycopg[binary]==3.2.*" "pyjwt[crypto]==2.10.*" "httpx==0.28.*"
COPY app.py /app.py
USER nobody
CMD ["python", "/app.py"]
