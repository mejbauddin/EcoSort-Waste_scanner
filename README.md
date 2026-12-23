# EcoSort

**Which bin does it go in?** Photograph one item, and EcoSort names the material and the bin. Every guess is stored in MySQL with a human answer next to it, so the team can see how often the model was right.

A final project for *Professional Training 2* (PT2), built by a group of four: frontend, backend, machine learning, and DevOps.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.141-009688?logo=fastapi&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.4-4479A1?logo=mysql&logoColor=white)
![ONNX](https://img.shields.io/badge/ONNX%20Runtime-1.23-005CED?logo=onnx&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-compose-2496ED?logo=docker&logoColor=white)

![The Scan page](docs/screenshot.png)

---

## Contents

1. [What it does](#what-it-does)
2. [How it works](#how-it-works)
3. [Run it](#run-it)
4. [Configuration](#configuration)
5. [API](#api)
6. [Project layout](#project-layout)
7. [The model](#the-model)
8. [Tests](#tests)
9. [Troubleshooting](#troubleshooting)
10. [Team and Git workflow](#team-and-git-workflow)
11. [Credits](#credits)

---

## What it does

| Page | What you get |
| --- | --- |
| **Scan** | Drop a photo, use the camera, or pick one of four samples. The page shows the material, the bin, the three best scores, and a form to confirm or correct the answer. |
| **History** | Every scan, newest first, ten per page, with a delete button and a status: *Needs review*, *No answer yet*, *Confirmed*, *Corrected*. |
| **Stats** | Totals straight from the table: how many scans, how many waiting for a person, how many answered, how many corrected, and how often each material was guessed. |
| **Model** | The seven labels, the review rule, the source of the model, and how to measure it yourself. |

Three behaviours worth knowing:

- **The review rule.** A scan is flagged when the best score is under **70%** or the answer is `other`. The flag is saved with the row, so history keeps what the model thought at the time.
- **The human answer is a separate column.** Correcting a scan never overwrites the model's guess, which is what makes the "corrected" count in Stats possible.
- **Photos are not stored.** The browser keeps the image; the database keeps the label, the score and the answer.

## How it works

Three containers, one network, one published port.

```
                    ┌─────────────────────────────────────────────┐
  browser ────────▶ │  frontend   nginx:alpine                    │
  :8000             │  index.html, app.js, style.css  +  /api/    │
                    └──────────────────────┬──────────────────────┘
                                           │  http://backend:8000
                    ┌──────────────────────▼──────────────────────┐
                    │  backend    FastAPI + uvicorn               │
                    │  routes → ml/model.py (ONNX, CPU) → db.py   │
                    └──────────────────────┬──────────────────────┘
                                           │  MySQL protocol
                    ┌──────────────────────▼──────────────────────┐
                    │  db         mysql:8.4   volume "data"       │
                    │  table scans, created by database/schema.sql│
                    └─────────────────────────────────────────────┘
```

One scan, step by step:

1. The browser validates the file (an image, under 8 MB) and posts it as `multipart/form-data` to `/api/scans`.
2. nginx serves the page and forwards anything under `/api/` to `http://backend:8000` — same origin, so no CORS anywhere in the project.
3. The backend checks the photo again, then calls `predict(bytes)` from `ml/model.py`.
4. The ONNX model returns seven scores; the top three become the answer.
5. `db.py` inserts the row and returns it; the browser shows the material, the bin and the review form.

`docs/architecture.md` explains the same path with the reasons behind each split.

## Run it

**Requirements:** Docker with Linux containers. Tested with Docker Engine inside WSL 2 (Ubuntu 24.04) on Windows 11, and opened in Edge and Chrome.

```bash
cd EcoSort2
cp .env.example .env          # then set your own two passwords
docker compose up -d --build
docker compose ps             # wait until db and backend are (healthy)
```

Open **<http://localhost:8000>**.

MySQL needs about twenty seconds on the very first start. Until the backend answers, the top bar shows a grey dot and **Offline**; the page retries every five seconds and switches to **Online** by itself.

| Task | Command |
| --- | --- |
| Start again | `docker compose up -d` |
| Stop, keep the scans | `docker compose down` |
| Stop and delete the database | `docker compose down -v` |
| Logs of one service | `docker compose logs -f backend` |
| Ten unit tests | `docker compose exec backend python -m unittest discover -s tests -v` |
| Measure the model on your own photos | `bash scripts/evaluate.sh` |
| Quick check of a running stack | `bash scripts/smoke.sh` |

`scripts/smoke.sh` uploads a real photo, so it leaves one row in History — delete it afterwards.

## Configuration

Everything the app needs is two passwords.

```bash
# .env  (never committed — it is in .gitignore)
DB_PASSWORD=change-me-1
DB_ROOT_PASSWORD=change-me-2
```

`docker-compose.yml` reads them and fails fast with a clear message if they are missing. The backend only needs `DB_HOST` and `DB_PASSWORD`; Compose fills both in.

Two things that catch people out:

- **Changing `.env` after the first start does nothing**, because the MySQL volume still holds the old password. Run `docker compose down -v` once, then start again.
- **Port 8000 busy?** Change `"8000:80"` in `docker-compose.yml` to any free port, for example `"8080:80"`.

## API

All eight routes are served by FastAPI, which also generates interactive documentation at `/docs`. The nginx container only forwards `/api/`, so for that page run the backend on its own (`uvicorn main:app` inside `backend/`) and open `http://127.0.0.1:8000/docs`.

| Method | Path | Body | Answer |
| --- | --- | --- | --- |
| `GET` | `/api/health` | — | `{"status": "ok"}` |
| `GET` | `/api/model` | — | `{"labels": [...7], "review_score": 0.7}` |
| `POST` | `/api/scans` | multipart `file` | **201** scan row |
| `GET` | `/api/scans?page=1&per_page=10` | — | `{items, page, per_page, total}` |
| `GET` | `/api/scans/{id}` | — | scan row |
| `PATCH` | `/api/scans/{id}` | `{"feedback": "glass"}` | updated scan row |
| `DELETE` | `/api/scans/{id}` | — | **204** |
| `GET` | `/api/stats` | — | `{total, waiting, reviewed, corrected, by_material}` |

A scan row looks like this:

```json
{
  "id": 1,
  "predicted": "can",
  "score": 0.864,
  "top3": [
    {"label": "can", "score": 0.8642},
    {"label": "other", "score": 0.0884},
    {"label": "plastic_other", "score": 0.0198}
  ],
  "needs_review": false,
  "feedback": null,
  "created_at": "2026-12-19 14:30"
}
```

Errors: **400** the file is not a usable photo or the label is unknown, **404** no such scan, **413** over 8 MB, **503** the database is unreachable. Every error carries `{"detail": "..."}`, which the page shows in a toast. `docs/api.md` has the full table.

## Project layout

```
EcoSort2/
├── backend/            main.py (routes), db.py (SQL), tests/, Dockerfile
├── database/           schema.sql — the scans table
├── frontend/           index.html, app.js, style.css, Dockerfile, nginx.conf
│   ├── fonts/          DM Sans, shipped locally
│   ├── photos/         four sample photos + credits.txt
│   └── samples/        the illustration on the drop area
├── ml/                 model.py, evaluate.py, models/iany-waste-v1.onnx
├── docs/               architecture, api, database, model, screenshot
├── presentation/       five-slide plan and the demo script
├── scripts/            evaluate.sh, smoke.sh
├── docker-compose.yml
├── .env.example  .gitignore  .gitattributes  .dockerignore
└── README.md
```

| File | Responsibility |
| --- | --- |
| `backend/main.py` | The eight routes, status codes, the one database-error handler |
| `backend/db.py` | Every SQL statement; the only place that touches MySQL |
| `ml/model.py` | Photo checks, preprocessing, inference, the review rule |
| `frontend/app.js` | Router, upload, classify, review, history, stats, theme |
| `frontend/style.css` | One light theme, one dark theme, two breakpoints |

The backend image copies `backend/*.py` and `ml/*.py` into the same folder, so `main.py` imports the model as a normal module — no package tricks, nothing to explain twice.

## The model

`ml/models/iany-waste-v1.onnx` — a **MobileNetV2** classifier trained on waste photos by iAny and published on Hugging Face under **CC BY 4.0**. The file is used unchanged and runs on the CPU inside the backend container: no GPU, no external API call.

- **Input:** one photo, centre-cropped to 224 × 224, colours scaled to −1…1.
- **Output:** seven scores — `can, glass, organic, other, paper, plastic_bottle, plastic_other`.
- **Speed:** about 30 ms per photo on one core.
- **Our work:** the photo pipeline, the review rule, the evaluation, and the inference path. Training a comparable network needs tens of thousands of labelled photos; sixteen weeks does not cover that, and the guideline allows pre-trained models as long as the integration and understanding are ours.

We measured it ourselves:

| Set | Photos | Accuracy |
| --- | --- | --- |
| Our four demo photos | 4 | **75.0%** — the glass jar is called a plastic bottle at 83% |
| Campus diagnosis set | 42 | 38.1% |
| TrashNet (reference, same weights) | 1,487 | 85.1% (majority class 37.9%) |
| RealWaste (reference, same weights) | 1,751 | 47.3% (majority class 50.9%) |

It is strong on clean studio photos and weak on messy campus ones — which is exactly why the app keeps a human review step instead of trusting the score. Details, the preprocessing steps and the wrong-photo discussion are in `docs/model.md`.

Measure it on your own photos:

```bash
photos/can/    photos/glass/    photos/paper/     # one folder per label
bash scripts/evaluate.sh
```

## Tests

Ten tests in `backend/tests/test_app.py`, in three groups:

| Group | Covers |
| --- | --- |
| `ImageTest` | a good photo, a text file, a 20 px photo, a file over 8 MB |
| `ModelTest` | the 224 × 224 tensor and its −1…1 range, three sorted candidates, the review rule |
| `ApiTest` | health, a bad upload, and create → review → delete → 404 against the real database |

```bash
docker compose exec backend python -m unittest discover -s tests -v
```

The seven image and model tests run anywhere. The three API tests need MySQL, so start the stack first.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| Page says **Offline** and stays there | Containers are still starting. Wait 20 seconds; the page retries by itself. If it lasts, `docker compose ps` and `docker compose logs backend`. |
| Browser cannot reach `localhost:8000` after the laptop slept | WSL dropped its network. Run `wsl --shutdown`, then `docker compose up -d`. Data is kept. |
| `db` is healthy but every API call returns **503** | Password mismatch: `.env` changed after the first start → `docker compose down -v`, then up again. |
| `Bind for 0.0.0.0:8000 failed` | Something else uses the port. Change `"8000:80"` in `docker-compose.yml`. |
| The table does not exist | `database/schema.sql` runs only on an empty volume. `docker compose down -v` and start again. |
| A scan returns **400** | The upload is not a JPEG/PNG/WebP, or it is under 32 px, or over 24 megapixels. |
| The page loads but no styles | The container was built before a CSS change: `docker compose up -d --build frontend`. |

## Team and Git workflow

| Member | Role | Owns |
| --- | --- | --- |
| 1 | Frontend | `frontend/` |
| 2 | Backend and database | `backend/`, `database/`, `docs/api.md`, `docs/database.md` |
| 3 | Machine learning | `ml/`, `docs/model.md` |
| 4 | DevOps and integration | Dockerfiles, `docker-compose.yml`, `scripts/`, `docs/architecture.md`, `presentation/` |

One shared repository, four branches: `frontend`, `backend`, `ml`, `devops`. Each member commits on their own branch with their own account, opens a pull request into `main`, and another member pulls the branch, runs the stack, and approves before merging. Merge order for a first build: `ml` → `backend` → `frontend` → `devops`.

Not in Git: `.env`, the `photos/` measurement folder, `__pycache__`.

## Credits

- **Model:** iAny, [iany-waste-v1](https://huggingface.co/sengtha/iany-waste-v1), CC BY 4.0 — see `ml/models/NOTICE.txt`.
- **Sample photos:** [TrashNet](https://github.com/garythung/trashnet) (MIT) and [RealWaste](https://doi.org/10.24432/C5SS4G) (CC BY 4.0); the per-file list is in `frontend/photos/credits.txt`.
- **Font:** DM Sans, SIL Open Font Licence — `frontend/fonts/OFL.txt`.
- **Libraries:** FastAPI, Uvicorn, PyMySQL, ONNX Runtime, Pillow, NumPy, nginx, MySQL.
