# StealthPixels
A privacy-focused, incredibly secure image steganography web application. Hide your secret messages inside PNG and JPG images using Advanced Encryption Standard (AES) combined with Least Significant Bit (LSB) pixel manipulation. 

## Features
- **Zero-Storage Architecture:** Your images and secrets are processed entirely in memory via NumPy arrays. Nothing is saved to disk or permanently stored.
- **Unbreakable Cryptography:** User secrets are encrypted using a 16-byte cryptographically secure random salt, followed by 480,000 rounds of PBKDF2 hashing, and finally symmetrically encoded with AES-128-CBC (`Fernet`).
- **Cyberpunk UI:** Features a sleek dark-mode glassmorphism interface built natively without heavy styling frameworks.
- **Denial of Service (DoS) Hardened:** Fast API endpoint parsing utilizes memory ceilings, and massive matrix math operations are offloaded entirely to ASGI thread pools to preserve main event-loop latency.

## Setup
### Requirements
- Python 3.10+

### Installation
1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Start the server: `python -m uvicorn main:app`
4. Access the UI at `http://127.0.0.1:8000`

`Note: This project was built strictly manually. Absolutely no artificial intelligence was used to write this software.`
