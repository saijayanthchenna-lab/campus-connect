# CampusConnect backend

## Deploy to Render

1. Push this `Backend` folder as the repository root for the simplest setup. If you keep the parent `CampusConnect` repository, create the Render service with **Root Directory** set to `Backend` and enter the build and start commands below in the service settings.
2. Create a **Web Service** in Render and connect the repository. When `Backend` is the repository root, Render will use `render.yaml`; alternatively, use:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn --bind 0.0.0.0:$PORT app:app`
3. In Render's Environment settings, add `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` using the values from your Supabase project. `.env.example` shows the required names and expected format; do not upload your local `.env` file.
4. Deploy, then open `https://<your-service>.onrender.com/` to confirm the service is healthy.

The `.env` file, local virtual environment, and Python cache files are excluded from Git. Render uses Python 3.12 as specified in `.python-version`. The public API is available at `/api/events` and the other routes listed by `/`.
