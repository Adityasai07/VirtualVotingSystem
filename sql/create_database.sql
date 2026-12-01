-- PostgreSQL: run each statement separately as an administrator, outside a transaction.
-- Skip CREATE ROLE if using an existing login. Replace the password before executing.
CREATE ROLE vvs LOGIN PASSWORD 'replace-with-a-strong-password';
CREATE DATABASE vvs_db OWNER vvs;
-- psql: connect with \connect vvs_db
-- pgAdmin: open a Query Tool connected to vvs_db.
-- Normal installation: run Django migrate; do not import schema manually.
