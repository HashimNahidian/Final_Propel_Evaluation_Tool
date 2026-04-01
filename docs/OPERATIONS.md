# Operations Runbook

## Health Checks

- Liveness: `GET /health/live`
- Readiness: `GET /health/ready`

## Logging

- API logs are structured JSON to stdout.
- Each request log includes method, path, status, duration, and client IP.

## Audit Logging

- API requests are written to `audit_logs`.
- To reduce write load (non-production), set `ENABLE_AUDIT_LOG=false`.

## Database Backups

1. Set environment variables:
   - `POSTGRES_USER`
   - `POSTGRES_PASSWORD`
   - `POSTGRES_DB`
   - `POSTGRES_HOST`
2. Run backup script:

```sh
sh infra/scripts/backup_postgres.sh
```

3. Verify backup file exists in `./backups` (or `BACKUP_DIR` if configured).

## Restore Test

1. Set the same DB variables as backup.
2. Set `BACKUP_FILE=/path/to/file.sql.gz`.
3. Run:

```sh
sh infra/scripts/restore_postgres.sh
```

## Release Checklist

- `alembic upgrade head` applied successfully.
- CI pipeline green.
- `ALLOW_BOOTSTRAP_MANAGER=false` in production.
- `SECRET_KEY` rotated and stored in secret manager.
- `CORS_ORIGINS` limited to deployed frontend domain.
- `TRUSTED_HOSTS` limited to deployed backend hostnames.
- `AUTH_COOKIE_SECURE=true` in production.
- HTTPS enforced at the load balancer or reverse proxy.
- Managed database backups verified.
- Dependency audit checks passing in CI.

## Production Hardening Checklist

- Set `APP_ENV=production`.
- Set a long random `SECRET_KEY` from your cloud secret manager.
- Set `CORS_ORIGINS` to the exact frontend origin, for example `https://app.example.com`.
- Set `TRUSTED_HOSTS` to the exact backend/API hostnames, for example `api.example.com`.
- Set `AUTH_COOKIE_SECURE=true`.
- Keep `ALLOW_BOOTSTRAP_MANAGER=false` except for a tightly controlled first-manager bootstrap window.
- Keep `ENABLE_AUDIT_LOG=true`.
- Leave `MAX_REQUEST_SIZE_BYTES` at a conservative value unless the product genuinely needs larger payloads.
- Put the app behind HTTPS and a reverse proxy or cloud load balancer.
- Restrict database network access so only the backend service can reach Postgres.

## CI Security Hygiene

- GitHub Actions runs backend tests, frontend build, Python dependency audit, and frontend dependency audit.
- Treat failed audit checks as release blockers unless a finding is reviewed and explicitly accepted.
- Re-run CI after dependency updates and before every production deploy.
