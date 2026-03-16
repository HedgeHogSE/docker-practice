FROM python:3.11-slim

RUN apt-get update && apt-get install -y cron libpq-dev gcc && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

RUN touch /var/log/cron.log

CMD echo "* * * * * . /etc/environment; /usr/local/bin/python -u /app/sync_app.py >> /var/log/cron.log 2>&1" > /etc/cron.d/sync-cron \
    && echo "" >> /etc/cron.d/sync-cron \
    && chmod 0644 /etc/cron.d/sync-cron \
    && crontab /etc/cron.d/sync-cron \
    && env > /etc/environment \
    && cron && tail -f /var/log/cron.log