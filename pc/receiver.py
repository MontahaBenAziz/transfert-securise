import time
from encryption import load_key, decrypt_packet

MAX_AGE = 300          # secondes
SEEN = {}              # nonce -> heure de réception


def process_received_packet(packet):
    master_key = load_key()
    # L'authentification GCM est vérifiée avant de rendre le moindre octet
    filename, data, nonce, timestamp = decrypt_packet(packet, master_key, b"U")

    now = time.time()
    if abs(now - timestamp) > MAX_AGE:
        raise ValueError("Paquet expiré (rejeu possible).")

    for n, t in list(SEEN.items()):
        if now - t > 2 * MAX_AGE:
            del SEEN[n]
    if nonce in SEEN:
        raise ValueError("Rejeu détecté.")
    SEEN[nonce] = now

    return filename, data