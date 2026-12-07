import sys
import urllib.request
import urllib.error
from flask import Flask, request, Response

REAL = "http://127.0.0.1:5001"                 # le vrai serveur
TAMPER = not (len(sys.argv) > 1 and sys.argv[1] == "off")

app = Flask(__name__)


def flip_last_bit(data):
    b = bytearray(data)
    b[-1] ^= 0x01
    return bytes(b)


@app.route("/<path:path>", methods=["GET", "POST"])
def proxy(path):
    body = request.get_data()

    # Téléphone -> PC : l'attaquant modifie le paquet envoyé
    if TAMPER and path == "upload" and body:
        print(f"[ATTAQUANT] Paquet intercepté ({len(body)} octets) : 1 bit modifié en transit")
        body = flip_last_bit(body)

    req = urllib.request.Request(
        f"{REAL}/{path}",
        data=body if request.method == "POST" else None,
        method=request.method,
        headers={"X-Token": request.headers.get("X-Token", "")},
    )
    try:
        with urllib.request.urlopen(req) as r:
            status, content, ctype = r.status, r.read(), r.headers.get("Content-Type")
    except urllib.error.HTTPError as e:
        status, content, ctype = e.code, e.read(), e.headers.get("Content-Type")

    # PC -> téléphone : l'attaquant modifie le paquet reçu
    if TAMPER and path.startswith("download/") and status == 200 and content:
        print(f"[ATTAQUANT] Paquet intercepté ({len(content)} octets) : 1 bit modifié en transit")
        content = flip_last_bit(content)

    return Response(content, status=status, content_type=ctype)


if __name__ == "__main__":
    print("Attaquant actif :" if TAMPER else "Proxy transparent (sans attaque) :", "port 5000")
    app.run(host="0.0.0.0", port=5000)