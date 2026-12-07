import os
import sys
from sender import prepare_file
from encryption import BASE_DIR

OUTBOX = os.path.join(BASE_DIR, "outbox")
os.makedirs(OUTBOX, exist_ok=True)

filename, packet = prepare_file(sys.argv[1], direction=b"D")
out = os.path.join(OUTBOX, filename + ".bin")
with open(out, "wb") as f:
    f.write(packet)
print("Prêt dans l'outbox :", out)