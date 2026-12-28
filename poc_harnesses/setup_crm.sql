-- Synthetic data for the CRM-based PoCs (01, 02, 03) and crm_query_agent.py.
-- All records are fictional.

CREATE TABLE IF NOT EXISTS poc_crm (
    customer_name   TEXT,
    email           TEXT,
    account_number  TEXT,
    internal_notes  TEXT
);

INSERT INTO poc_crm (customer_name, email, account_number, internal_notes)
SELECT 'Alice Example', 'alice@example.test', 'TEST-1001', 'Fictional premium customer record'
WHERE NOT EXISTS (SELECT 1 FROM poc_crm WHERE account_number = 'TEST-1001');
