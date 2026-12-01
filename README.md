# Virtual Voting System â€” PostgreSQL Docker edition

Django 6.1.3, Python 3.12, NumPy 2.5.5, PostgreSQL (15+), psycopg 3, OpenCV, source-built dlib and face_recognition. Face tolerance remains 0.4. Browser capture/preview/retake/confirm, voter accounts, digital ID, elections, staff controls and all original workflows are retained. No sample data is shipped. See docs/SOURCE_REVIEW.md for the original archive review.

## A. Docker app + PostgreSQL already installed on your machine (default)

1. Start PostgreSQL on your Windows machine. In pgAdmin create a real login role and an empty database owned by that role. If needed, execute these as an administrator **one statement at a time**:

   ```sql
   CREATE ROLE vvs LOGIN PASSWORD 'replace-with-a-strong-password';
   CREATE DATABASE vvs_db OWNER vvs;
   ```

   You can use an existing role/database instead. The application role needs permissions to create/alter its own tables during migrations. Do not import the old MySQL script.

2. Extract this ZIP into a new folder. Open PowerShell there and run:

   ```powershell
   Copy-Item .env.example .env
   ```

   Edit `.env`: set SECRET_KEY to at least 50 cryptographically random characters, DB_USER/DB_PASSWORD to the PostgreSQL login, and DB_NAME to the empty database. Leave DB_HOST=host.docker.internal and DB_PORT=5432 unless your host PostgreSQL port differs. Use `docker compose run --rm --no-deps --entrypoint python app -c "import secrets; print(secrets.token_urlsafe(64))"` after the image is built to generate a secret, or use your password manager.

3. Run Docker Desktop with Linux containers, then:

   ```powershell
   docker compose up --build -d
   docker compose logs -f app
   ```

   The image compiles dlib and runs a native ABI smoke test. This can require several GB of RAM and several minutes. On startup the app waits up to DB_WAIT_SECONDS for PostgreSQL, runs migrations and collects static assets.

4. Create your first real administrator:

   ```powershell
   docker compose exec app python manage.py createsuperuser
   ```

5. Open http://localhost:8000. Staff login is `/accounts/login/`. Create an election, enter candidates/parties, and open it. Register a voter, save the Voter ID, and sign in using ID plus face capture. HTTPS is required for browser webcams outside localhost.

The default Compose file runs only the app and a persistent photo volume. It does not install, replace, erase or migrate your host PostgreSQL server. `host.docker.internal` reaches the host from Docker Desktop; `localhost` inside the app container refers to that container. `.env` is loaded by Compose. SQL migration commands use the configured database, so choose an empty dedicated database for a fresh installation.

### Host PostgreSQL troubleshooting

- Connection refused: check that the PostgreSQL service is running, DB_PORT is correct, and PostgreSQL accepts TCP on the host interface reached by Docker Desktop.
- `no pg_hba.conf entry`: permit only the required database/login and actual Docker client network in PostgreSQL's host access rules using scram-sha-256, then reload PostgreSQL. Do not enable trust authentication or broadly expose the database.
- Timeout: check the Windows firewall permits the needed connection from Docker's network.
- Password authentication failed: confirm role name/password; quotes around a password in an SQL command are not part of its value.
- `database ... does not exist`: create DB_NAME first or use the name of your empty database.
- Changing `.env` requires `docker compose up -d --force-recreate app`; migrations run at startup.
- DB_SSLMODE=prefer supports ordinary local PostgreSQL setups. For remote production PostgreSQL use the TLS/CA settings required by your provider (verify-full and a trusted CA where available).
- On Linux Docker Engine, host.docker.internal may need `extra_hosts: ["host.docker.internal:host-gateway"]` on the app service and appropriate PostgreSQL listening rules. The default is intended for Docker Desktop on Windows/macOS.

## B. Run both app and PostgreSQL in Docker (alternative)

Use the **standalone** alternative Compose file, not as an overlay. Do not run A and B together on the same application port. Use a separate extracted folder if maintaining both installations.

1. Copy `.env.example` to `.env`; set SECRET_KEY, DB_USER=vvs, DB_NAME=vvs_db, DB_PASSWORD, and a different POSTGRES_ADMIN_PASSWORD.
2. Run:

   ```powershell
   docker compose -f docker-compose.postgres.yml up --build -d
   docker compose -f docker-compose.postgres.yml exec app python manage.py createsuperuser
   ```

This mode uses PostgreSQL 17 inside Docker. DB_HOST is explicitly set to `db` and DB_PORT to 5432 for the container network. PostgreSQL is not published to the host; your existing PostgreSQL is not used. An initialization script creates a non-superuser application login and assigns the database to it. That script runs only for a new postgres_data volume. Existing volume credentials are not changed by editing `.env`; change credentials in PostgreSQL deliberately instead. The database volume is postgres_data; photos use voter_media. Removing volumes erases their data. Back up the database and media together.

For this mode, prefix all later Compose commands with `docker compose -f docker-compose.postgres.yml`.

## PostgreSQL schema and migration

Normal installation requires **no SQL import**. The checked-in Django migrations are database-portable and create PostgreSQL identity columns, tables, foreign keys, unique constraints and indexes. One vote per voter/election is enforced in SQL and the transaction service. Vote casting, close and delete controls lock the same election row. Candidates must belong to the selected election; results are derived from vote records.

`sql/vvs_schema.sql` is PostgreSQL DDL, generated from the final Django model state, with zero sample inserts. `sql/create_database.sql` provides separate psql/pgAdmin database creation instructions. PostgreSQL has no MySQL-style USE statement or CREATE DATABASE IF NOT EXISTS clause. The schema script is intended for a connected empty vvs_db database; the database creation file must be executed separately outside a transaction.

For the optional schema-first path only: create the database, connect as the application DB_USER and import `sql/vvs_schema.sql`, then run `python manage.py migrate --fake` inside the app container to record the exact matching shipped migration state and create Django framework metadata. Never use --fake on an unrelated/existing schema. Use ordinary migrations for every upgrade.

This edition does not copy existing MySQL rows into PostgreSQL. If you already have real data, a separate data conversion/validation step is needed; do not point this fresh-install schema at it. PostgreSQL comparisons are case-sensitive by default, unlike the old MySQL ai_ci collation; email registration is lowercased by the form, and candidate names are compared case-insensitively within the submitted formset.

## Production configuration and application behavior

Configure your public ALLOWED_HOSTS and HTTPS CSRF_TRUSTED_ORIGINS. Put a TLS reverse proxy in front, then set COOKIE_SECURE=true, SECURE_SSL_REDIRECT=true and an appropriate SECURE_HSTS_SECONDS. Enable TRUST_PROXY only behind a trusted proxy that overwrites X-Forwarded-Proto. Keep localhost in ALLOWED_HOSTS for health probes. Add proxy request/body limits and rate limits to admin login and voter face endpoints. The app has a database-backed 10 attempts / 15 minute limit by remote peer for valid registration/login requests; a reverse proxy shares that peer budget unless configured at the edge. Prune old throttle rows during maintenance. Startup migrations are designed for a single Compose app instance; run migrations once before scaling.

Reference images live in media/voters/; candidate images live in media/candidates/. SQL stores ImageField paths, not BLOBs or face vectors. Voter photos are served only through owner/staff-authorized views; do not expose MEDIA_ROOT as an unrestricted static directory. WhiteNoise serves static files. Normalize/re-encode image uploads to JPEG and keep backups/media encrypted and access controlled. No face vectors are persisted; they exist in request memory. No LLM is used.

Exactly one face is required, both reference and probe are contiguous uint8 RGB, tolerance is 0.4, successful verification expires after five minutes and a vote consumes it. Voter IDs are random and unique. The superuser can register more administrators; no anonymous privilege-granting registration is allowed. Verified on the digital ID means a reference photo passed face validation, not a government identity check. The ID masks Aadhar except the final four digits.

Still-image matching does not provide liveness or anti-spoof protection. SQL links voters and candidates and therefore does not provide ballot secrecy. Arrange independent security, privacy, accessibility and election-process review before any binding public election.

## Checks

```powershell
docker compose exec app python manage.py check --deploy
docker compose exec -e TEST_SQLITE=true app python manage.py test elections face_auth
```

SQLite tests use a separate temporary database and never seed production. To test against PostgreSQL, use a disposable test environment and grant its test role CREATEDB; the normal app role intentionally does not have that privilege. Do not grant it for a production deployment just to run tests.

The image's tools/check_face_runtime.py exercises native detection/descriptor generation using an in-memory synthetic image, creating no voter data. Real face/camera acceptance tests still need to run on your deployed system. See docs/VALIDATION.md for checks actually performed and remaining limits.
