# All of Xpertia in one box: the finished website next to the API, behind one address.
# Railway builds this by itself. It works on any other host that runs Docker too.

FROM node:24-bookworm AS website
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
ENV NEXT_PUBLIC_API_URL=/api NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM python:3.14-slim-bookworm
WORKDIR /xpertia/api
COPY api/requirements.txt ./
RUN pip install --no-cache-dir --root-user-action=ignore -r requirements.txt
COPY api/app ./app
COPY --from=website /web/out /xpertia/web/out
# Not the all-powerful user, in case someone ever breaks in
RUN useradd --system xpertia
USER xpertia
# The login cookie only travels over https, and no other website may talk to the API.
# Secrets are never written here. They belong in the settings of the host.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 COOKIE_SECURE=true WEB_ORIGIN= INVITE_ONLY=true
CMD ["sh", "-c", "exec uvicorn app.online:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
