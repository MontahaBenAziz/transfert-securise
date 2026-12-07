import os
from encryption import load_key, encrypt_packet


def prepare_file(file_path, direction=b"D"):
    master_key = load_key()
    with open(file_path, "rb") as f:
        data = f.read()

    filename = os.path.basename(file_path)
    packet = encrypt_packet(data, filename, master_key, direction)
    print("Fichier préparé :", filename)
    return filename, packet