# Local development

The web dashboard runs with `make dev`. To start PostgreSQL and the read-only API, copy `.env.example` to `.env`, set `POSTGRES_PASSWORD` to a strong URL-safe local value, and run:

```bash
docker compose up --build
```

The API is available at `http://localhost:8000`; its database migrations run at container startup. Docker Compose binds both service ports to localhost. The API has no authentication, rate limiting, or database authorization and is suitable for local development only. Production deployment, durable job execution, and scheduled audits are not provided.
