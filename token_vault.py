"""A vault for each Slack user's Pulse tokens: envelope encryption with an AWS KMS key."""
import json, os
import boto3, psycopg
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from psycopg.rows import dict_row

KMS_KEY = os.getenv("PULSE_KMS_KEY", "alias/pulse-tokens")
VAULT_URL = os.getenv("VAULT_URL", "postgresql://pulse_vault:vault@localhost:5432/pulse_control")
kms = boto3.client("kms")

def context(slack_user_id: str) -> dict:
    """Says whose token this is. KMS refuses to unlock the data key with any other context."""
    return {"purpose": "pulse-token", "slack_user_id": slack_user_id}

def seal(slack_user_id: str, tokens: dict) -> dict:
    key = kms.generate_data_key(KeyId=KMS_KEY, KeySpec="AES_256", EncryptionContext=context(slack_user_id))
    nonce = os.urandom(12) 
    ciphertext = AESGCM(key["Plaintext"]).encrypt(nonce, json.dumps(tokens).encode(), slack_user_id.encode())
    return {"ciphertext": ciphertext, "nonce": nonce, "encrypted_key": key["CiphertextBlob"]}
    # key["Plaintext"] is dropped here: only the locked copy of the data key is kept

def unseal(slack_user_id: str, row: dict) -> dict:
    key = kms.decrypt(CiphertextBlob=row["encrypted_key"], EncryptionContext=context(slack_user_id))
    plain = AESGCM(key["Plaintext"]).decrypt(row["nonce"], row["ciphertext"], slack_user_id.encode())
    return json.loads(plain)

def save(slack_user_id: str, tokens: dict) -> None:
    row = seal(slack_user_id, tokens)
    with psycopg.connect(VAULT_URL) as conn:
        conn.execute("""INSERT INTO slack_tokens (slack_user_id, ciphertext, nonce, encrypted_key)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (slack_user_id) DO UPDATE SET ciphertext = EXCLUDED.ciphertext,
                            nonce = EXCLUDED.nonce, encrypted_key = EXCLUDED.encrypted_key, updated_at = now()""",
                     (slack_user_id, row["ciphertext"], row["nonce"], row["encrypted_key"]))

def load(slack_user_id: str) -> dict | None:
    with psycopg.connect(VAULT_URL) as conn:
        row = conn.cursor(row_factory=dict_row).execute("SELECT ciphertext, nonce, encrypted_key FROM slack_tokens WHERE slack_user_id = %s",
                           (slack_user_id,)).fetchone()
    return unseal(slack_user_id, row) if row else None