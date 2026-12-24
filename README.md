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

## Who can join

New people need a friend's invite link, which everyone finds on the People page. The very first person doesn't need one.
Set `INVITE_ONLY=false` to open the door for everyone. If someone forgot their password, run this in `api/`, and the new
one is shown: `venv\Scripts\python -m app.new_password their_username`

## Put it online

Online, the website and the API are one program with one address: `api/app/online.py` gives out the finished pages, and
the API lives under `/api`. The `Dockerfile` puts it together, and `railway.json` tells [Railway](https://railway.com) how
to run it. Another host that runs Docker works too.

It needs two secret values in the settings of the host, never in a file: `DATABASE_URL` and a new `SECRET_KEY` of at least
32 characters. For voice chat it also needs the three `LIVEKIT_` values, and for "Own topic" the `GROQ_API_KEY`.

To try it on your own computer, build the website with `NEXT_PUBLIC_API_URL=/api` and run
`venv\Scripts\python -m uvicorn app.online:app` in `api/`.

## Check it

Run `npm test` in the main folder. It runs every test, builds the website and looks for unsafe packages and leaked secrets.
The tests use their own throwaway database, never the one in `api/.env`.

## Questions

Most questions are made by code: `api/app/recipes/` writes a new one every time and works out the answer itself.
`api/tests/brute.py` and `api/tests/brute_geometry.py` solve each kind again in another way, to check the answers.
The AI writes harder ones ahead of time. By hand, in `api/`: `venv\Scripts\python -m app.fill_bank 9` asks for level 9.
To have the API do it a little at a time all day, set `BANK_DAILY_REQUESTS=70` in `api/.env`.

## Points and levels

Every topic, like geometry, has its own points. Every 500 points is one level, from 1 to 10, and the level decides how
hard the questions are and how long each one may take. The players never choose it. The rule for winning and losing
points is in `api/app/points.py`, and `shared/points-table.json` keeps the website's copy the same.
In a new topic people start at half of their best one, at most 1,000. From 2,000 points, 5 point challenges a day count.
What a profile shows about someone's matches is worked out in `api/app/record.py`.

## Open another topic

1. Write its recipes in `api/app/recipes/`, at least 12 kinds for every level, each with a second solver in `api/tests/`.
2. Add it to `TOPICS` in `api/app/fields.py` and in `web/lib/fields.ts`.
