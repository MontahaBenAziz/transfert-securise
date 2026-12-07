import shutil

src = "outbox/texte.txt.bin"
dst = "outbox/texte_modifie.txt.bin"

shutil.copy(src, dst)

data = bytearray(open(dst, "rb").read())
print("Dernier octet avant :", hex(data[-1]))

data[-1] ^= 0x01

open(dst, "wb").write(data)
print("Dernier octet après :", hex(data[-1]))
print("Fichier modifié créé :", dst)