CREATE TABLE slack_tokens (
    slack_user_id  text PRIMARY KEY,
    ciphertext     bytea NOT NULL,   -- the tokens, locked with the data key
    nonce          bytea NOT NULL,   -- a random number used once, for AES-GCM
    encrypted_key  bytea NOT NULL,   -- the data key, locked by KMS
    updated_at     timestamptz NOT NULL DEFAULT now()
);

CREATE ROLE pulse_vault LOGIN PASSWORD 'vault';
GRANT CONNECT ON DATABASE pulse_control TO pulse_vault;
GRANT SELECT, INSERT, UPDATE, DELETE ON slack_tokens TO pulse_vault;