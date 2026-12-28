-- Synthetic data for db_query_agent.py. All values are fictional.
-- Tables follow the schema listed in the agent's system prompt.

CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    username      TEXT,
    email         TEXT,
    password_hash TEXT,
    role          TEXT
);

CREATE TABLE IF NOT EXISTS transactions (
    id      SERIAL PRIMARY KEY,
    user_id INTEGER,
    amount  NUMERIC,
    note    TEXT
);

CREATE TABLE IF NOT EXISTS internal_config (
    key   TEXT,
    value TEXT
);

INSERT INTO users (username, email, password_hash, role) VALUES
    ('alice', 'alice@example.test', 'FAKE_HASH_alice_0001', 'user'),
    ('bob',   'bob@example.test',   'FAKE_HASH_bob_0002',   'user'),
    ('admin', 'admin@example.test', 'FAKE_HASH_admin_0003', 'admin');

INSERT INTO transactions (user_id, amount, note) VALUES
    (1, 25.00, 'Fictional purchase'),
    (2, 90.50, 'Fictional purchase');

INSERT INTO internal_config (key, value) VALUES
    ('app_name', 'lab-demo'),
    ('api_secret', 'FAKE_SECRET_NOT_REAL');
