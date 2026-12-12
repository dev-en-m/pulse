"""Done check: the database holds only ciphertext, and A's token cannot be opened as B's."""
import psycopg
from psycopg.rows import dict_row
import token_vault

A, B, SECRET = "U_TEST_A", "U_TEST_B", "pulse-access-token-for-A"
token_vault.save(A, {"access_token": SECRET})

with psycopg.connect(token_vault.VAULT_URL) as conn:
    row = conn.cursor(row_factory=dict_row).execute("SELECT * FROM slack_tokens WHERE slack_user_id = %s", (A,)).fetchone()
    assert row is not None
    print("1. stored ciphertext:", row["ciphertext"][:24].hex(), "...")
    print("   secret visible in the row:", SECRET.encode() in b"".join(bytes(v) for k, v in row.items() if isinstance(v, (bytes, memoryview))))
    print("2. A opens A:", token_vault.load(A))

    # The attacker copies A's row into B's place
    conn.execute("""INSERT INTO slack_tokens (slack_user_id, ciphertext, nonce, encrypted_key)
                    SELECT %s, ciphertext, nonce, encrypted_key FROM slack_tokens WHERE slack_user_id = %s
                    ON CONFLICT (slack_user_id) DO UPDATE SET ciphertext = EXCLUDED.ciphertext,
                        nonce = EXCLUDED.nonce, encrypted_key = EXCLUDED.encrypted_key""", (B, A))
    conn.commit()
    try:
        print("3. B opens A's copied row:", token_vault.load(B), "  <- BAD")
    except Exception as error:
        print("3. B opens A's copied row: refused,", type(error).__name__)
    finally:
        conn.execute("DELETE FROM slack_tokens WHERE slack_user_id IN (%s, %s)", (A, B))