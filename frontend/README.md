# Frontend

Four pages in one HTML file: Scan, History, Stats, Model. No framework, no build
step, no npm. One CSS file, one JS file, one local font.

## Files

```
index.html    the four sections, the header, the toast
app.js        routing, upload, classify, review, history, stats, theme
style.css     one light theme, one dark theme, two breakpoints
logo.svg      the leaf mark
fonts/        DM Sans 400 and 700, used through @font-face
photos/       the four sample photos and credits.txt
samples/      the illustration inside the drop area
nginx.conf    served by the frontend container, forwards /api/ to the backend
```

## How a page switch works

Each section has an id and starts hidden. The links are plain `#hash` anchors.
`showPage()` reads `location.hash`, hides every section, shows the matching one,
sets `aria-current` on the active link, and calls the loader for that page. No
router library is involved.

## How a scan works

`showPhoto()` receives a file from the picker, the camera input or drag-and-drop.
It rejects anything that is not an image and anything over 8 MB, shows a preview,
and enables the button. Then `POST /api/scans` with `FormData`, and `showResult()`
fills in the material, the bin, the three scores and the review form. Saving the
answer is a `PATCH` with the chosen label.

`MATERIALS` in `app.js` is the only place that decides how a label is displayed:
name, bin sentence, and which colour tile to use.

## Running it

The page calls `/api/...` on the same origin, so it needs the containers:

```bash
cp .env.example .env
docker compose up -d --build
```

Open http://localhost:8000. Editing `index.html`, `app.js` or `style.css` needs
`docker compose up -d --build frontend`, because the files are copied into the
image, not mounted.

## Things to be able to explain

- Why the hash router instead of a framework: four pages, no shared state worth a
  dependency, and this way the whole thing is one file anyone can read.
- Why validation appears in both the browser and the API: the browser gives a
  fast clear message, the API is the real gate because a browser can be bypassed.
- Why `textContent` for names and `innerHTML` only for markup built from
  `MATERIALS`: no uploaded file name ever reaches the DOM as HTML.
