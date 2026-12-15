FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV DM_DEMO=1
CMD ["sh", "scripts/start.sh"]
