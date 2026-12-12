"""Two calls: one with Pulse's label (allowed), one without a label (must be refused)."""
import os
import boto3

kms = boto3.client("kms")
key = os.environ["PULSE_KMS_KEY"]
ok = kms.generate_data_key(KeyId=key, KeySpec="AES_256",
                           EncryptionContext={"purpose": "pulse-token", "slack_user_id": "U_TEST"})
print("with label:", ok["KeyId"])
try:
    kms.generate_data_key(KeyId=key, KeySpec="AES_256")
    print("without label: ALLOWED (the policy condition is missing!)")
except kms.exceptions.ClientError as error:
    print("without label: refused,", error.response["Error"]["Code"])