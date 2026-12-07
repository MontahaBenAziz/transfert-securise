import os
import time
import struct
import hmac
import hashlib
from Crypto.Cipher import AES
from Crypto.Hash import SHA256
from Crypto.Protocol.KDF import HKDF

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KEY_FILE = os.path.join(BASE_DIR, "secret.key")

VERSION = 1
HEADER_FMT = "!BcQ12s"          # version, direction, horodatage, nonce
HEADER_SIZE = struct.calcsize(HEADER_FMT)   # 22 octets
TAG_SIZE = 16


def generate_key():
    key = os.urandom(32)
    with open(KEY_FILE, "wb") as f:
        f.write(key)
    return key


def load_key():
    if not os.path.exists(KEY_FILE):
        return generate_key()
    with open(KEY_FILE, "rb") as f:
        key = f.read()
    if len(key) != 32:
        raise ValueError("Clé secrète invalide.")
    return key


def derive_key(master_key):
    return HKDF(master_key, 32, b"SecureTransfer-v1", SHA256, context=b"AES-256-GCM")


def api_token(master_key):
    return hmac.new(master_key, b"API-TOKEN", hashlib.sha256).hexdigest()


def encrypt_packet(data, filename, master_key, direction):
    name = filename.encode("utf-8")
    if len(name) > 255:
        raise ValueError("Nom de fichier trop long.")

    plaintext = struct.pack("!H", len(name)) + name + data
    nonce = os.urandom(12)
    header = struct.pack(HEADER_FMT, VERSION, direction, int(time.time()), nonce)

    cipher = AES.new(derive_key(master_key), AES.MODE_GCM, nonce=nonce)
    cipher.update(header)                      # en-tête authentifié
    ciphertext, tag = cipher.encrypt_and_digest(plaintext)
    return header + ciphertext + tag


def decrypt_packet(packet, master_key, expected_direction):
    if len(packet) < HEADER_SIZE + TAG_SIZE + 2:
        raise ValueError("Paquet invalide.")

    header = packet[:HEADER_SIZE]
    version, direction, timestamp, nonce = struct.unpack(HEADER_FMT, header)
    if version != VERSION or direction != expected_direction:
        raise ValueError("Paquet invalide (version ou direction).")

    ciphertext, tag = packet[HEADER_SIZE:-TAG_SIZE], packet[-TAG_SIZE:]
    cipher = AES.new(derive_key(master_key), AES.MODE_GCM, nonce=nonce)
    cipher.update(header)
    try:
        plaintext = cipher.decrypt_and_verify(ciphertext, tag)
    except ValueError:
        raise ValueError(
            "ALERTE : fichier modifié ou authentification échouée ! "
            "Déchiffrement bloqué."
        )

    name_len = struct.unpack("!H", plaintext[:2])[0]
    filename = plaintext[2:2 + name_len].decode("utf-8")
    data = plaintext[2 + name_len:]
    return filename, data, nonce, timestamp