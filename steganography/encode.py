import base64
import math
import os
import cv2
import numpy as np
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

BITS = 2
HIGH_BITS = 256 - (1 << BITS)
LOW_BITS = (1 << BITS) - 1
BYTES_PER_BYTE = math.ceil(8 / BITS)
FLAG = '%'

def get_fernet(password: str, salt: bytes) -> Fernet:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    return Fernet(base64.urlsafe_b64encode(kdf.derive(password.encode())))

def insert(img: np.ndarray, msg: str, password: str = None) -> np.ndarray:
    if password:
        # Generate pristine 16-byte random salt to mathematically defeat precomputation
        salt = os.urandom(16)
        f = get_fernet(password, salt)
        salt_b64 = base64.b64encode(salt).decode('utf-8')
        enc_msg = f.encrypt(msg.encode('utf-8')).decode('utf-8')
        # Structure payload boundary
        msg = f"{salt_b64}:{enc_msg}"

    ori_shape = img.shape
    total_elements = np.prod(ori_shape)
    max_bytes = total_elements // BYTES_PER_BYTE
    
    msg_wrapped = f'{len(msg)}{FLAG}{msg}'
    if len(msg_wrapped) > max_bytes:
        raise ValueError(f"Payload capacity exhausted. Requires: {len(msg_wrapped)}B, Max: {max_bytes}B")
        
    data = img.flatten()
    
    # Inlined algorithmic bitwise injection for deterministic O(1) op scaling 
    for idx, val in enumerate(msg_wrapped):
        char_val = ord(val)
        for bit_idx in range(BYTES_PER_BYTE):
            data_idx = idx * BYTES_PER_BYTE + bit_idx
            data[data_idx] &= HIGH_BITS
            data[data_idx] |= (char_val >> (BITS * bit_idx)) & LOW_BITS

    return data.reshape(ori_shape)
