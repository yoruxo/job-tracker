# JobTrack: AI-powered job application tracker

React + TypeScript (Vite) · FastAPI · PostgreSQL · OpenAI · SES/SMTP reminders

## Run locally
1. `cp .env.example .env` and set `SECRET_KEY` and `OPENAI_API_KEY`.
2. `docker compose up --build`
3. Web: http://localhost:5173 · API docs: http://localhost:8000/docs

Reminders: with `SMTP_HOST` empty, emails are printed to the API log. A job runs every 15 minutes and emails once for interviews starting within 24 hours (changing the interview date re-arms the reminder).

## Deploy on AWS (suggested)
- **Database:** RDS PostgreSQL (private subnet). Set `DATABASE_URL=postgresql+psycopg://user:pass@host:5432/db`.
- **API:** build `backend/` into ECR, run on App Runner or ECS Fargate. Keep `SECRET_KEY`, `OPENAI_API_KEY` and SMTP creds in Secrets Manager. Run one task, or move the reminder job to EventBridge Scheduler calling a protected endpoint; otherwise each replica sends duplicate emails.
- **Email:** Amazon SES (verify your domain, leave the sandbox) using its SMTP credentials.
- **Web:** `npm run build` in `frontend/`, upload `dist/` to S3 behind CloudFront, and route `/api/*` to the API origin so the same-origin calls work.
- Use HTTPS everywhere and set `CORS_ORIGINS` to your CloudFront domain.

## Before production
Replace `create_all` with Alembic migrations, add rate limiting on login and analyze, and add tests. Resume text is sent to OpenAI, so say so in your privacy policy.
