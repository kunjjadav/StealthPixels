import base64
import math
import cv2
import numpy as np
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

BITS = 2
LOW_BITS = (1 << BITS) - 1
BYTES_PER_BYTE = math.ceil(8 / BITS)
FLAG = '%'
MAX_HEADER_SCAN_BYTES = 100 # Mitigates infinite-loop memory starvation 

def get_fernet(password: str, salt: bytes) -> Fernet:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    return Fernet(base64.urlsafe_b64encode(kdf.derive(password.encode())))

def extract(img: np.ndarray, password: str = None) -> str:
    data = img.flatten()
    total = data.shape[0]
    res, idx = '', 0
    
    # Pass 1: Bound-checked header extraction to intercept corrupted/empty matrices
    while idx < min(total // BYTES_PER_BYTE, MAX_HEADER_SCAN_BYTES):
        val = 0
        for bit_idx in range(BYTES_PER_BYTE):
            val |= (data[idx * BYTES_PER_BYTE + bit_idx] & LOW_BITS) << (bit_idx * BITS)
        ch = chr(val)
        idx += 1
        if ch == FLAG:
            break
        res += ch
        
    if not res.isdigit():
        raise ValueError("Steganographic structural signature failed. No payload detected.")
        
    msg_len = int(res)
    end = idx + msg_len
    if end > total // BYTES_PER_BYTE:
        raise ValueError("Steganographic length pointer exceeds physical boundary allocations.")

    secret_chars = []
    # Pass 2: Inlined payload deserialization
    while idx < end:
        val = 0
        for bit_idx in range(BYTES_PER_BYTE):
            val |= (data[idx * BYTES_PER_BYTE + bit_idx] & LOW_BITS) << (bit_idx * BITS)
        secret_chars.append(chr(val))
        idx += 1
        
    secret = ''.join(secret_chars)

    if password:
        try:
            salt_b64, ciphertext = secret.split(':', 1)
            salt = base64.b64decode(salt_b64)
            f = get_fernet(password, salt)
            secret = f.decrypt(ciphertext.encode('utf-8')).decode('utf-8')
        except ValueError:
            raise ValueError("Corrupted data boundary execution. Payload compromised or invalid state.")
        except Exception as e:
            raise ValueError("Cryptographic Integrity Check failed. Incorrect passphrase or modified cipher.") from e

    return secret
