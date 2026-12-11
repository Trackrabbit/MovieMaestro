# MovieMaestro

Backend API for MovieMaestro.

**Tech stack:** Python, Flask, SQLAlchemy (Flask-SQLAlchemy), Flask-Migrate

## Setup

1. Clone the repository and enter it:

   ```bash
   git clone <your-repo-url>
   cd MovieMaestro
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create your local `.env` from the template, then fill in your own values:

   ```bash
   cp moviemaestro/.env.example .env
   ```

5. Run the app from the project root:

   ```bash
   flask --app "moviemaestro:create_app('development')" run --debug
   ```

   Or run it as a module:

   ```bash
   python -m moviemaestro
   ```

   The app runs at http://127.0.0.1:5000.

## Environment variables

Set these in `.env` in the project root. `.env` is git-ignored. Never commit real values.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Database connection string. Development falls back to `sqlite:///dev.db` (stored in `instance/`) if unset. Testing and production require it. |
| `JWT_SECRET` | Secret used to sign JWTs. Required in every environment. |

`moviemaestro/.env.example` lists every variable name with placeholder values.

## Migrations

Database migrations use Flask-Migrate. The `migrations/` folder doesn't exist yet. Once it's created and committed, set up the database with:

```bash
flask --app moviemaestro:create_app db upgrade
```

Until then there is nothing to run. To create the first migration (maintainers only):

```bash
flask --app moviemaestro:create_app db init
flask --app moviemaestro:create_app db migrate -m "Describe the change"
flask --app moviemaestro:create_app db upgrade
```