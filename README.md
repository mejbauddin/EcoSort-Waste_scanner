# EcoSort

Upload a photo of one item and the page tells you which bin it belongs in. A
small image classifier guesses the material, the bin is shown next to it, and the
scan is saved in MySQL. If the guess is wrong, whoever is using the page can pick
the right material, and that answer is stored next to the model's guess. The
Stats page counts both, so we can say how often the model was right.

This is our final project for Professional Training 2. Four people: frontend,
backend, machine learning, Docker..

![The scan page](screenshot.png)

## How to run

Docker with Linux containers is all you need. We ran it inside WSL Ubuntu and
opened the page from Windows.

```bash
cd EcoSort2
cp .env.example .env
# open .env and set two passwords
docker compose up -d --build
docker compose ps
```

`docker compose ps` should show db and backend as healthy in about twenty
seconds. Then open http://localhost:8000.

Other commands:

```bash
docker compose down                  # stop, scans stay in the volume
docker compose down -v               # stop and throw the database away
docker compose logs -f backend       # see requests and errors
docker compose exec backend python -m unittest discover -s tests -v
bash scripts/smoke.sh                # health, model, one upload, stats
bash scripts/evaluate.sh             # accuracy on photos you label yourself
```

The passwords live in `.env`, which is in `.gitignore`. If you change them later,
the MySQL volume still has the old ones, so run `docker compose down -v` once and
start again. If port 8000 is busy, change `"8000:80"` in `docker-compose.yml`.

## The four pages

Scan is the main one. Drop a photo, use the camera, or click one of four sample
photos. It shows the material, the bin, the three best scores, and a select box
where you can say what you would have called it.

History lists every scan, newest first, ten per page, with a delete button. Each
row shows the status: needs review, no answer yet, confirmed, or corrected to
something else.

Stats reads the table and shows the totals. How many scans, how many are waiting
for a person, how many were answered, how many were corrected, and how often each
material came up.

Model explains what is running behind the page and how to measure it. It is also
where the 70% rule is described.

A scan gets flagged when the best score is below 70% or the label is Other. The
flag is written with the row, so an old scan still shows what the model thought
at the time. Corrections go into their own column and never overwrite the guess.
The photo itself is never stored, only the label, the score and the answer.

## What is where

```
backend/main.py      the eight routes
backend/db.py        every SQL query, nothing else
database/schema.sql  the scans table
frontend/            index.html, app.js, style.css, fonts, sample photos
ml/model.py          photo checks, preprocessing, prediction
ml/evaluate.py       accuracy script
docs/                architecture, api, database, model notes
scripts/             smoke.sh, evaluate.sh
presentation/        slide plan and demo steps
```

The API is eight routes under `/api`. Health and model are simple reads. Scans
can be created, listed, read, updated with an answer, and deleted, and stats
returns the counts. `docs/api.md` lists them with the status codes.

## The model

`ml/models/iany-waste-v1.onnx` is a MobileNetV2 trained on waste photos by iAny.
It is on Hugging Face under CC BY 4.0 and we use the file unchanged, on the CPU,
inside the backend container. Nothing calls an outside service.

Photos are centre cropped to 224x224 and scaled to -1..1 before they go in. Seven
scores come out, one per label, and we keep the top three. One photo takes about
30 ms.

Our own numbers: 75% on the four demo photos, 38% on a set of 42 campus photos we
took. The same weights score 85% on TrashNet and 47% on RealWaste, so clean
studio photos are fine and messy real ones are not. That is why the app asks a
person when the score is low. More in `docs/model.md`.

To measure it yourself, make one folder per label inside `photos/` and run
`bash scripts/evaluate.sh`. It prints accuracy and a line per label.

## Tests

Ten tests in `backend/tests/test_app.py`. They check the photo rules, the 224x224
tensor, the review rule, and the API against the real database. With the stack
running:

```bash
docker compose exec backend python -m unittest discover -s tests -v
```

## When it does not work

If the page says Offline and stays that way, the containers are probably still
starting. Give it twenty seconds, then look at `docker compose ps` and
`docker compose logs backend`.

If the browser cannot reach localhost:8000 after the laptop has been asleep, WSL
has dropped its network. Run `wsl --shutdown` and then `docker compose up -d`.
Nothing in the database is lost.

If every call returns 503, the password in `.env` does not match the volume any
more. `docker compose down -v`, then up again. The same fix applies when the
table is missing, because `schema.sql` only runs on an empty volume.

If the page loads without any styling, the frontend container is older than the
CSS. `docker compose up -d --build frontend`.

## Team and Git

One repository, four branches: `frontend`, `backend`, `ml`, `devops`. Each of us
commits on our own branch with our own account, then opens a pull request into
main. Someone else pulls that branch, runs the stack, and approves before it is
merged. For a first build the order is ml, then backend, then frontend, then
devops, because the backend image copies the model and Compose needs both
Dockerfiles.

Work split: frontend owns `frontend/`. Backend owns `backend/`, `database/`,
`docs/api.md` and `docs/database.md`. Machine learning owns `ml/` and
`docs/model.md`. DevOps owns the Dockerfiles, `docker-compose.yml`, `scripts/`,
`docs/architecture.md` and `presentation/`.

`.env`, `photos/` and `__pycache__` are not in Git.

## Credits

Model by iAny, [iany-waste-v1](https://huggingface.co/sengtha/iany-waste-v1),
CC BY 4.0. Sample photos come from TrashNet (MIT) and RealWaste (CC BY 4.0); the
file names are in `frontend/photos/credits.txt`. Font is DM Sans, SIL Open Font
Licence. Libraries we used: FastAPI, Uvicorn, PyMySQL, ONNX Runtime, Pillow,
NumPy, nginx and MySQL.
