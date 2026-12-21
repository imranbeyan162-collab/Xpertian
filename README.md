# Xpertia

Mathematics as a live competition. `web/` is the website (Next.js) and `api/` is the server (FastAPI and Postgres).

## Set up

1. Copy `api/.env.example` to `api/.env` and fill it in.
2. In `api/`: `python -m venv venv`, then `venv\Scripts\python -m pip install --upgrade pip -r requirements-dev.txt`
3. In `web/`: `npm install`

## Run it

- API, in `api/`: `venv\Scripts\python -m uvicorn app.main:app --reload`
- Website, in `web/`: `npm run dev`, then open http://localhost:3000

Starting the API also adds any missing tables and columns to the database in `api/.env`.

## Check it

Run `npm test` in the main folder. It runs every test, builds the website and looks for unsafe packages and leaked secrets.
The tests use their own throwaway database, never the one in `api/.env`.

## Questions

Most questions are made by code: `api/app/recipes/` writes a new one every time and works out the answer itself.
The AI writes harder ones ahead of time. By hand, in `api/`: `venv\Scripts\python -m app.fill_bank 9` asks for level 9.
To have the API do it a little at a time all day, set `BANK_DAILY_REQUESTS=70` in `api/.env`.

## Open another field

Add its key to `OPEN_FIELDS` in `api/app/fields.py` and in `web/lib/fields.ts`.
