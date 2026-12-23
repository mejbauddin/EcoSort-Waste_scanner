# Backend

FastAPI, one table, eight routes. Every SQL statement lives in `db.py`, so the
routes stay short enough to read on one screen.

## Files

```
main.py            the eight routes and the status codes
db.py              connect(), shape() and one function per query
requirements.txt   the pins used in the image
tests/             ten tests and one sample photo
Dockerfile         python 3.12 slim, model copied next to main.py
../database/schema.sql   the scans table
```

## The routes

```
GET    /api/health            touches the database, so "ok" means all three containers talk
GET    /api/model             the seven labels and the 70% threshold
POST   /api/scans             201, one row, from a multipart "file"
GET    /api/scans             page and per_page, both clamped
GET    /api/scans/{id}        404 when there is no such row
PATCH  /api/scans/{id}        {"feedback": "glass"}, must be one of the labels
DELETE /api/scans/{id}        204
GET    /api/stats             total, waiting, reviewed, corrected, by_material
```

Status codes carry meaning: 400 the photo is unusable or the label is unknown,
404 missing row, 413 over 8 MB, 503 the database is down. The 503 comes from a
single exception handler for `pymysql.MySQLError`, so no route repeats it.

## The database layer

`connect()` reads `DB_HOST` and `DB_PASSWORD` from the environment and returns a
connection with `DictCursor` and `autocommit`. `shape()` is the only place that
turns a row into JSON values: the JSON column is parsed, the float is rounded to
three decimals, the boolean is cast, and the timestamp is formatted.

`add_scan()` inserts with placeholders, reads `lastrowid`, then re-reads the row,
so the response is exactly what `GET /api/scans/{id}` would return.

## Running it on its own

```bash
cd backend
pip install -r requirements.txt
DB_HOST=127.0.0.1 DB_PASSWORD=... uvicorn main:app --port 8000
```

`main.py` does `from model import predict`, so `model.py` and `models/` have to sit
next to it. The Dockerfile does that copy; by hand it is:

```bash
cp ../ml/model.py . && cp -r ../ml/models .
```

## Tests

```bash
docker compose exec backend python -m unittest discover -s tests -v
```

Seven tests cover the photo checks, the tensor and the review rule and need
nothing. The three in `ApiTest` create, review and delete a row, so they need the
stack running.

## Things to be able to explain

- Why one table: one reader, one writer, one row per scan. A `top3` table would
  add a join and buy nothing.
- Why `feedback` is a separate column: the model's guess must survive, otherwise
  the "corrected" count in Stats is impossible.
- Why 503 instead of a 500 traceback: the demo should show a sentence, not a stack.
