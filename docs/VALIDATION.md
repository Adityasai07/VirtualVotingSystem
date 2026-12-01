# PostgreSQL edition validation

Validated using Python 3.12.14, Django 6.1.3, psycopg 3.3.9 and WhiteNoise 6.12.0.

- All 14 application tests passed in an isolated SQLite test database after the PostgreSQL conversion. They cover atomic duplicate handling/unique constraints, invalid candidates, closed elections, session expiry, identity spoofing, CSRF, photo/staff authorization, protected election deletion, page rendering, successful/failed face login, registration file persistence and restricted staff registration.
- Face service unit tests mock native detectors and verify contiguous uint8 RGB, no-face/multiple-face errors, capture validation and the preserved 0.4 threshold.
- Django checks passed; migration consistency check reported no changes. Existing migrations remain database-portable.
- collectstatic passed (132 files copied; 396 post-processed).
- JavaScript passed node --check. Every project Python file compiled successfully.
- PostgreSQL DDL compiled using Django's PostgreSQL backend and psycopg, in offline collect_sql mode targeting PostgreSQL 17. It contains 15 framework/application tables, generated identity columns, unique constraints, indexes and foreign keys, with no sample inserts.
- Both Compose files were manually reviewed. Default mode runs the app against a host PostgreSQL server. The standalone alternative runs the app with a PostgreSQL 17 service and a restricted application role initialized on an empty volume.
- ZIP integrity and delivered file hashes were verified.

Not executed here: Docker build or docker compose config (Docker unavailable), actual PostgreSQL connections/schema import, PostgreSQL-specific concurrency tests, database initialization shell scripts in a running PostgreSQL image, real native dlib processing or browser webcam acceptance. YAML parsing tools were unavailable; no automated Compose validation is claimed. SQLite tests do not validate PostgreSQL row locks. The image runs the included native detection/descriptor smoke test during the target build. Host PostgreSQL must be configured and reachable before the default deployment succeeds.

The localhost example leaves HTTPS-only cookies/redirect/HSTS disabled. Set production TLS variables before a public deployment; HSTS preload remains deliberately disabled. Application behavior and identity/ballot limitations are documented in README.md.
