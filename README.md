# BriefReady

![BriefReady Homepage](screenshots/briefready-homepage.png)

**BriefReady turns a vague client message into a clear, evidence-linked project brief.**

Instead of guessing from text, BriefReady separates each requirement into **confirmed**, **unclear**, or **missing**. It keeps every claim tied to the original client message, finds contradictions, asks useful follow-up questions, and generates a structured brief that can be reviewed and edited.

It supports pasted messages, WhatsApp exports, screenshots, reference images, optional Gemini assistance, and both local and Supabase account storage.

---

## Why BriefReady?

Client requests often contain mixed priorities, missing details, and statements that may or may not be requirements. BriefReady helps builders:

- Turn a short or unstructured request into a project checklist
- Distinguish confirmed facts from assumptions
- Find conflicting requirements
- Prepare focused questions for the client
- Keep replies and follow-up answers linked to the source message
- Save, reopen, search, and edit briefs
- Generate a clean brief text for proposal or planning work

Phone numbers and email addresses are masked before text is analysed or sent to Gemini.

---

## Features

### Request analysis

- Paste a client message or import a WhatsApp `.txt` or `.zip` export
- Automatically detect website, app, design, video, event, or general project briefs
- Separate confirmed, unclear, and missing requirements
- Link each confirmed point back to its exact source text
- Detect contradictions and vague answers
- Generate follow-up questions and numbered client replies
- Merge a client's reply back into the existing brief

### Images and references

- Read JPG, PNG, WebP, and GIF images up to 5 MB
- Detect and extract screenshot text locally with OpenCV
- Import chat screenshots as message rows
- Review reference images and their colours
- Add still or moving references without treating an image as proof
- Optionally ask Gemini to inspect an image

### Accounts and storage

- **Guest mode:** analyse and copy briefs without an account
- **Local mode:** SQLite accounts and briefs on one computer
- **Supabase mode:** hosted accounts, private brief history, and activity logs
- Session token authentication in local mode
- Row-level security in the Supabase schema

### Interface

- React 19 + Vite frontend
- Responsive desktop and mobile layout
- Dark and light themes
- History search and brief cards
- Points, proof, questions, brief, and checklist views
- Autosave for signed-in users
- Accessible keyboard-friendly tabs and dialogs

---

## How It Works

```text
Client message
      |
      +--> Text or WhatsApp chat
      |         |
      |         +--> Privacy masking
      |
      +--> Screenshot or reference image
                |
                +--> OpenCV image inspection
                |       or optional Gemini Vision
                |
                v
      Rule-based extraction and matching
                |
                +--> Optional Gemini fallback for leftover text
                |
                v
      Confirmed / unclear / missing points
                |
                +--> Contradiction and question detection
                |
                v
      Evidence-linked brief and follow-up replies
```

The rule engine extracts requirements, labels them, and checks evidence before finalising a brief. Gemini is only used when configured and only for text that the local rules cannot classify—or for every message when `GEMINI_USE=always`.

---

## Tech Stack

**Frontend**

- React 19
- Vite 8
- Tailwind CSS 4
- Lucide icons
- Supabase JavaScript client

**Backend**

- Python
- FastAPI
- Pydantic
- Uvicorn
- SQLite or Supabase/PostgreSQL

**AI and image processing**

- Google Gemini API
- OpenCV
- Pillow
- NumPy
- Tesseract OCR

**Testing**

- pytest

---

## Project Structure

```text
BriefReady/
├── backend/
│   ├── ai/             # Local and Gemini extraction
│   ├── api/            # Analysis, brief, import, and log routes
│   ├── auth/           # Local and Supabase authentication
│   ├── importers/      # WhatsApp and image import
│   ├── privacy/        # Phone and email masking
│   ├── rules/          # Project checklists and extraction pipeline
│   ├── storage/        # SQLite and Supabase repositories
│   ├── config.py
│   ├── main.py
│   └── models.py
├── frontend/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── api.js
│       ├── auth.js
│       └── App.jsx
├── database/
│   └── schema.sql      # Supabase database schema
├── evaluation/
├── tests/
├── Dockerfile
├── render.yaml
├── requirements.txt
└── requirements-dev.txt
```

---

## Requirements

- Python 3.13 recommended
- Node.js 22 recommended
- Tesseract OCR for local image text extraction
- A browser with JavaScript enabled

The Docker setup includes Tesseract automatically.

---

## Local Development

### 1. Clone the repository

```bash
git clone https://github.com/Ryzen-Starbit/BriefReady.git
cd BriefReady
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

For a private local installation, the supplied example already enables local mode:

```env
LOCAL_MODE=1
GEMINI_API_KEY=
GEMINI_USE=leftovers
GEMINI_MODELS=gemini-3.5-flash-lite,gemini-3.1-flash-lite
```

Briefs and local accounts are stored in `local.db` by default. Set `LOCAL_DB` to use a different SQLite path.

### 3. Start the backend

Create a virtual environment and install the Python dependencies:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

Install and start:

```bash
pip install -r requirements-dev.txt
uvicorn backend.main:app --reload --port 8000
```

The API is available at `http://127.0.0.1:8000`. Health status is available at `http://127.0.0.1:8000/health`.

### 4. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Vite will print the local frontend URL, usually `http://localhost:5173`.

---

## Environment Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `LOCAL_MODE` | `0` | Set to `1` to use local SQLite accounts and briefs |
| `LOCAL_DB` | `local.db` | SQLite database path in the project root |
| `GEMINI_API_KEY` | empty | Google AI Studio key for Gemini text or image analysis |
| `GEMINI_USE` | `leftovers` | Use `leftovers` or `always` |
| `GEMINI_MODELS` | Gemini lite model list | Comma-separated fallback model names |
| `AI_TIMEOUT` | `30` | Gemini request timeout in seconds |
| `SUPABASE_URL` | empty | Supabase project URL |
| `SUPABASE_ANON_KEY` | empty | Supabase anonymous key |
| `RATE_LIMIT` | `20` | Requests allowed by the rate limiter |

When Supabase URL and key are both set, hosted accounts and brief storage take priority over local mode.

Never commit `.env`, API keys, database files, or account credentials.

---

## Optional Gemini Setup

1. Create a Google AI Studio API key.
2. Add it to `.env`:

```env
GEMINI_API_KEY=your_key_here
GEMINI_USE=leftovers
```

With `GEMINI_USE=leftovers`, Gemini receives only text that local rules could not confidently classify.

With `GEMINI_USE=always`, Gemini receives every message. This is more useful for sparse or unusual requests but sends more text to Google.

Gemini image analysis is opt-in per image and is never used for the initial local image check.

---

## Supabase Setup

BriefReady supports hosted accounts and storage through Supabase.

1. Create a Supabase project.
2. Run [database/schema.sql](database/schema.sql) in the Supabase SQL editor.
3. Add the project URL and anonymous key to `.env`:

```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_anon_key
LOCAL_MODE=0
```

The schema includes:

- User profiles and usernames
- User-owned briefs
- Saved sources and evidence
- Questions and activity logs
- Row-level security policies

Do not use the Supabase service-role key in the frontend or in `SUPABASE_ANON_KEY`.

---

## Docker

Build and run the complete app in a container:

```bash
docker build -t briefready .
docker run --env-file .env -p 8000:8000 briefready
```

Open `http://localhost:8000`.

The Docker image builds the React frontend, serves it through FastAPI, and installs Tesseract OCR.

For Render, the included `render.yaml` defines a Docker web service with a `/health` health check.

---

## Testing

Run the backend test suite:

```bash
pytest
```

Build the frontend to verify the production bundle:

```bash
cd frontend
npm run build
```

---

## API Overview

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `GET` | `/api/config` | Account and feature configuration |
| `POST` | `/api/analyze` | Analyse text or a WhatsApp chat |
| `POST` | `/api/reply` | Merge a client reply into a brief |
| `POST` | `/api/refresh` | Recalculate and revalidate a brief |
| `POST` | `/api/explain` | Explain a specific extracted point |
| `POST` | `/api/try` | Check an individual quote |
| `POST` | `/api/import/whatsapp` | Import a WhatsApp export |
| `POST` | `/api/import/media` | Inspect an uploaded image |
| `GET/POST` | `/api/briefs` | List or create briefs |
| `GET/PUT/DELETE` | `/api/briefs/{id}` | Open, update, or delete a brief |

---

## Privacy Notes

- Local image inspection does not save the uploaded image.
- Email addresses and phone numbers are masked before analysis.
- Brief evidence is checked so saved confirmed claims must exist in the source text.
- User accounts and briefs can remain entirely local with SQLite.
- Supabase mode stores data remotely and uses row-level security.
- Gemini text and image calls are optional and clearly controlled in the interface.

---

## Limitations

- Some project decisions remain subjective and require client confirmation.
- OCR quality depends on screenshot resolution, blur, and font readability.
- WhatsApp exports work best when exported without media.
- Gemini is a fallback or optional image tool, not the source of truth.
- A reference image can show style or structure but cannot prove a written requirement.

---

## Contributing

Contributions are welcome.

1. Fork the repository
2. Create a focused feature or fix branch
3. Add or update relevant tests
4. Run the test suite and frontend build
5. Open a pull request

Please keep changes privacy-conscious and ensure all claim evidence remains traceable to the source text.

---

## License

License information has not been provided for this repository. Please confirm the intended license before reusing or distributing the project.
