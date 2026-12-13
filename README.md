<p align="center">
  <img src="docs/banner.svg" alt="voiceauth" width="100%">
</p>

<p align="center">
  <b>Two-factor login: password first, then your voice.</b><br>
  A starter template with a React frontend, a Flask API and the database of your choice.<br>
  One command starts everything.
</p>

<p align="center">
  <a href="https://github.com/Metopher/voiceauth/generate"><img alt="Use this template" src="https://img.shields.io/badge/Use_this_template-15171b?style=for-the-badge&logo=github&logoColor=white"></a>
</p>

<p align="center">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-15171b?style=flat-square">
  <img alt="Docker Compose" src="https://img.shields.io/badge/docker-compose-15171b?style=flat-square&logo=docker&logoColor=white">
  <img alt="React" src="https://img.shields.io/badge/react-19-15171b?style=flat-square&logo=react&logoColor=white">
  <img alt="Flask" src="https://img.shields.io/badge/flask-3-15171b?style=flat-square&logo=flask&logoColor=white">
  <img alt="Databases" src="https://img.shields.io/badge/db-MongoDB_%7C_Postgres_%7C_MySQL_%7C_SQLite-e4572e?style=flat-square">
</p>

<br>

<p align="center">
  <img src="docs/voice.png" alt="Voice check step with a live microphone level meter" width="100%">
</p>

<table>
  <tr>
    <td width="50%"><img src="docs/signin.png" alt="Sign in, step 1: password"></td>
    <td width="50%"><img src="docs/signed-in.png" alt="Signed in after both checks"></td>
  </tr>
  <tr>
    <td align="center"><sub>Step 1: password</sub></td>
    <td align="center"><sub>Signed in after both checks</sub></td>
  </tr>
</table>

> [!NOTE]
> This is a learning project, not production security. Read [Limitations](#limitations) before using it for anything real.

## Features

- **Two checks.** A password, then a voice match against a stored voiceprint ([Resemblyzer](https://github.com/resemble-ai/Resemblyzer) embeddings and cosine similarity).
- **No setup.** `docker compose up` starts the website, the API and a database, and creates the tables.
- **Your database.** MongoDB, PostgreSQL, MySQL or SQLite, chosen with one setting.
- **Privacy by design.** Raw audio is deleted after processing; only a 256-number voiceprint is stored.
- **Short-lived, single-purpose tokens** link the steps, so the password step can't be skipped.
- **Rate limiting** on sign-up, login and voice checks.
- **Works with any frontend.** The React app is an example; the API is plain JSON and form uploads.

## Quick start

1. Click **[Use this template](https://github.com/Metopher/voiceauth/generate)** (or clone this repo).
2. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/).
3. Run:

   ```bash
   docker compose up --build
   ```

4. Open **http://localhost:8080**, sign up, record 3 voice samples, then sign in.

That's it. The database is created automatically, and a secret key for login tokens is generated on first start and stored in the database. The first build takes a few minutes because it downloads PyTorch.

## Choose your database

| Database | Command |
|---|---|
| MongoDB (default, bundled) | `docker compose up --build` |
| PostgreSQL (bundled) | `docker compose -f docker-compose.yml -f docker-compose.postgres.yml up --build` |
| MySQL (bundled) | `docker compose -f docker-compose.yml -f docker-compose.mysql.yml up --build` |
| Your own database (Atlas, an existing server...) | Set `DATABASE_URL` in `.env`, then `docker compose -f docker-compose.yml -f docker-compose.external.yml up --build` |

`DATABASE_URL` decides which storage code runs: `mongodb://` and `mongodb+srv://` use `backend/storage/mongo_store.py`; `postgresql://`, `mysql://` and `sqlite:///` use `backend/storage/sql_store.py` (SQLAlchemy). Tables and indexes are created on start.

The bundled databases use the password `voiceauth`. That is safe only because they publish no ports, so nothing outside Docker can reach them; change it before exposing one.

**Your app can keep its own database.** This service stores only its own data (users, voiceprints, login attempts). Your app links its data to the user `id` that `/api/auth/me` returns, whatever database your app uses.

## Settings

Copy `.env.example` to `.env` to change anything. Every setting is optional.

| Variable | Default | What it does |
|---|---|---|
| `DATABASE_URL` | bundled MongoDB | Which database to use |
| `JWT_SECRET` | generated and saved in the database | Signs login tokens. Set it yourself if your backend verifies tokens directly |
| `VOICE_THRESHOLD` | `0.78` | Minimum voice similarity (0 to 1) to pass |
| `ALLOWED_ORIGINS` | `http://localhost:8080` | Websites allowed to call the API, comma separated |
| `RATE_LIMIT` | `10 per minute` | Attempts per IP on sign-up, login and voice checks |
| `DEBUG_SCORES` | `false` | Return the match score in responses, for tuning only |

## Using it in your own app

- **Change the pages:** the React app is in `frontend/src` (`pages/SignUp.tsx`, `pages/SignIn.tsx`, `pages/Success.tsx`). Replace `Success.tsx` with your app, or copy the pages and `services/api.tsx` into an existing React project.
- **Protect your own API:** after sign-in the browser holds a session token. Send it to your backend, and have your backend check it in one of two ways:
  - call `GET /api/auth/me` with `Authorization: Bearer <token>`; a 200 response returns `{ id, username, email }`, or
  - set `JWT_SECRET` yourself and verify the token (HS256) in your backend. Accept it only if `purpose` is `"session"`; the user id is in `sub`.

## How it works

**Enrollment.** The browser records 3 samples. The backend converts each one to 16 kHz mono audio with ffmpeg, trims silence, and turns it into a 256-number embedding with [Resemblyzer](https://github.com/resemble-ai/Resemblyzer). The three embeddings are averaged into one voiceprint and saved. The raw audio is deleted right after processing.

**Verification.** The login recording is turned into an embedding the same way and compared with the stored voiceprint using cosine similarity. At or above the threshold, the login succeeds.

**Tokens.** Three short-lived JWTs, each with a `purpose`, connect the steps, so nobody can skip the password:

| Token | Lifetime | Issued by | Accepted by |
|---|---|---|---|
| `enroll` | 15 min | `/register`, or `/login` if no voice is enrolled yet | `/enroll-voice` |
| `pending` | 5 min | `/login` (password correct) | `/verify-voice` |
| `session` | 60 min | `/verify-voice` (voice matched) | `/me` |

## API

| Method | Endpoint | Needs | Purpose |
|---|---|---|---|
| GET | `/api/health` | nothing | Health check |
| POST | `/api/auth/register` | nothing | Create a user, return an enroll token |
| POST | `/api/auth/enroll-voice` | enroll token | Save the voiceprint from 3+ samples (`samples` form field) |
| POST | `/api/auth/login` | nothing | Check the password, return a pending token (or an enroll token if sign-up was never finished) |
| POST | `/api/auth/verify-voice` | pending token | Compare the voice (`sample` form field), return a session token. 403 if the voice doesn't match |
| GET | `/api/auth/me` | session token | The signed-in user: `id`, `username`, `email` |

## Project structure

```
docker-compose.yml           website + API + MongoDB
docker-compose.*.yml         switch to Postgres, MySQL or your own database
backend/
  app.py                     Flask app, waits for the database, rate limits
  config.py                  every setting, read from environment variables
  storage/                   database code: base.py (the interface), mongo_store.py, sql_store.py
  routes/auth.py             every endpoint: register, enroll, login, verify, me
  services/voice_service.py  embeddings, averaging, similarity
  utils/                     tokens.py (JWT, @requires_token), audio.py (ffmpeg)
  threshold_test.py          tool for choosing the voice threshold
frontend/
  src/pages/                 SignUp, SignIn, Success
  src/components/            VoiceRecorder, ProtectedRoute
  src/services/api.tsx       all API calls
  nginx.conf                 serves the site and forwards /api to the backend
```

## Running without Docker

You need Python 3.12, Node.js 20+ and [ffmpeg](https://ffmpeg.org/) on your PATH. With no `DATABASE_URL`, the backend uses a local SQLite file, so no database server is needed.

```bash
# backend
cd backend
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
pip install --no-deps resemblyzer==0.1.4
python app.py                                        # http://localhost:5000

# frontend, in a second terminal
cd frontend
npm install
npm run dev                                          # http://localhost:5173
```

Resemblyzer is installed with `--no-deps` because its `webrtcvad` dependency has no prebuilt packages for newer Pythons; `webrtcvad-wheels` in `requirements.txt` replaces it.

## Choosing the voice threshold

The threshold must sit between how you score against yourself and how other people score against you. `backend/threshold_test.py` measures both. Create this folder layout locally (it is git-ignored because it holds voice recordings):

```
backend/test_audio/
  enroll/      3 clips of you, simulating sign up
  genuine/     6+ more clips of you in varied conditions
  impostor/    clips of other people, ideally on the same microphone
```

Then run:

```bash
cd backend
python threshold_test.py   # needs the backend's Python packages and ffmpeg
# or inside Docker:
docker compose run --rm -v ./backend/test_audio:/app/test_audio backend python threshold_test.py
```

It prints the score of every clip, the false-reject and false-accept rates at each threshold, and a suggested value for `VOICE_THRESHOLD` in `.env`. Use clips of 10 seconds or more of continuous speech. Short or very different recordings give unreliable scores.

## Limitations

- **Replay attacks.** A recording of your voice can pass the check. The sentence shown on screen is displayed but not verified. Fixing this needs speech-to-text to confirm the user said the displayed phrase.
- **Voice cloning.** Modern voice synthesis can imitate voices, so voice should only be a second factor behind the password.
- **Provisional threshold.** It was tuned on a small number of clips, and the impostor recordings were compressed phone audio, which likely makes the result look better than it is. Re-tune with more people on the same microphone.
- **Rate limiting is per server process and in memory.** It resets when the backend restarts and isn't shared between several backend containers.
- **HTTPS.** The microphone and tokens need HTTPS outside `localhost`. Put the site behind a proxy with a certificate (Caddy, Cloudflare, your host's load balancer).
- **Token storage.** The session token lives in `sessionStorage`. A production app would use an httpOnly cookie.

## License

[MIT](LICENSE): free to use, change and share, including in commercial projects, as long as the copyright notice stays.
