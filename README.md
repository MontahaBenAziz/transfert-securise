# transfert-securise
<div align="center">

# 🔐 Secure File Transfer — Téléphone ↔ PC

**Transfert sécurisé de fichiers via Wi-Fi avec AES-256-GCM**

![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python)
![React Native](https://img.shields.io/badge/React_Native-Expo-61DAFB?logo=react)
![Security](https://img.shields.io/badge/Encryption-AES--256--GCM-success)
![Network](https://img.shields.io/badge/Network-Wi--Fi-orange)

</div>

---

## 📌 Présentation

**Secure File Transfer** permet d'échanger des fichiers entre un téléphone et un PC à travers un réseau Wi-Fi, en garantissant la confidentialité et l'intégrité des données.

L'objectif principal est de **détecter toute modification d'un fichier pendant son transfert** : grâce au chiffrement authentifié **AES-256-GCM**, une modification non autorisée fait échouer la vérification et le fichier est rejeté, dans les deux sens.

## 🎯 Objectifs

- 🔒 **Confidentialité** : le contenu et le nom du fichier sont chiffrés.
- 🛡️ **Intégrité et authenticité** : toute altération est détectée.
- 🚫 **Anti-rejeu** : un paquet déjà utilisé ou trop ancien est refusé.
- 📱 **Communication téléphone ↔ PC** via Wi-Fi.

## ⚙️ Mécanismes de sécurité

| Mécanisme | Description |
|---|---|
| **AES-256-GCM** | Chiffrement authentifié (tag de 16 octets) |
| **HKDF-SHA256** | Dérivation de la clé de chiffrement |
| **Nonce 96 bits** | Aléatoire à chaque envoi |
| **En-tête authentifié (AAD)** | Version, direction et horodatage protégés |
| **Anti-rejeu** | Nonce déjà vu ou paquet de plus de 5 minutes refusé |
| **Jeton d'accès** | Jeton dérivé de la clé, envoyé dans `X-Token` |
| **Nom de fichier chiffré** | Le nom est chiffré avec le contenu |

## 🏗️ Architecture

```mermaid
flowchart LR
    A["📱 Téléphone<br/>React Native (Expo Go)"] <-->|"HTTP sur Wi-Fi<br/>paquets chiffrés"| B["💻 PC<br/>Python + Flask"]
    K["🔑 Clé secrète partagée"] -.-> A
    K -.-> B
```

| Route | Rôle |
|---|---|
| `GET /ping` | Test de connexion |
| `POST /upload` | Le téléphone envoie un fichier chiffré |
| `GET /outbox` | Liste des fichiers préparés par le PC |
| `GET /download/<nom>` | Le téléphone télécharge un fichier |
| `POST /done/<nom>` | Supprime le fichier de l'outbox après réception |

**Format du paquet :** `[en-tête 22 octets : version | direction | horodatage | nonce] [données chiffrées : nom + contenu] [tag 16 octets]`

## 📁 Structure du projet

```text
transfert-securise/
├── pc/
│   ├── encryption.py       # Clés, AES-GCM, format du paquet
│   ├── sender.py           # Prépare un fichier à envoyer
│   ├── receiver.py         # Vérifie le paquet, l'horodatage et le nonce
│   ├── server.py           # Serveur Flask, jeton d'accès
│   ├── send_to_phone.py    # Dépose un paquet dans outbox
│   ├── mitm.py             # 🧪 Simulation d'une attaque MITM
│   ├── attack.py           # 🧪 Tests d'attaque
│   ├── tamper.py           # 🧪 Modification d'un bit
│   └── requirements.txt
├── mobile/
│   ├── App.js              # Interface et appels réseau
│   ├── lib/secure.js       # Mêmes algorithmes qu'en Python
│   └── package.json
└── README.md
```

## 🛠️ Technologies

| Technologie | Utilisation |
|---|---|
| Python + Flask | Serveur PC |
| PyCryptodome | AES-GCM et HKDF côté PC |
| React Native + Expo Go | Application mobile |
| @noble/ciphers, @noble/hashes | AES-GCM, HKDF et HMAC côté téléphone |

## 🚀 Installation

### 1. Serveur PC

```bash
cd pc
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python server.py
```

Au premier lancement, `secret.key` est générée. Pour l'afficher en hexadécimal :

```bash
python -c "from encryption import load_key; print(load_key().hex())"
```

### 2. Application mobile

```bash
cd mobile
npm install
npx expo start
```

1. Scanner le QR code avec **Expo Go** (PC et téléphone sur le même Wi-Fi).
2. Saisir l'**IP du PC** (`ipconfig`) et la **clé** (64 caractères hexadécimaux).
3. Toucher **Enregistrer la clé**.

## 📲 Utilisation

- **Téléphone → PC :** *Envoyer un fichier au PC*. Le fichier arrive dans `pc/inbox/`.
- **PC → téléphone :** `python send_to_phone.py chemin\du\fichier.pdf`, puis dans l'app *Voir les fichiers du PC* et *Recevoir*.

**Types de fichiers :** tous (PDF, images, Word, Excel, texte, audio, ZIP, vidéo…), car le chiffrement travaille sur des octets bruts. Pour un dossier, le compresser en ZIP. Rester sous **10 à 20 Mo**.

## 🧪 Tests de sécurité

### Attaque « homme du milieu »

Le proxy `mitm.py` se place entre le téléphone et le serveur et modifie 1 bit de chaque paquet.

```powershell
# Terminal 1 : vrai serveur sur le port 5001
$env:PORT="5001"
python server.py

# Terminal 2 : proxy attaquant sur le port 5000 (ajouter « off » pour un proxy transparent)
python mitm.py
```

L'application garde la même IP (port 5000) et passe donc par le proxy.

| Sens | Où l'altération est détectée | Résultat |
|---|---|---|
| Téléphone → PC | Le serveur | `Rejeté : ALERTE…` (HTTP 400), rien dans `inbox` |
| PC → téléphone | L'application | `Erreur : ALERTE…`, aucun fichier produit |

### Autres attaques (`attack.py`)

| Attaque | Résultat attendu |
|---|---|
| Sans jeton valide | 403 |
| Rejeu du même paquet | Rejeté |
| 1 bit modifié | Rejeté |
| Mauvaise direction | Rejeté |
| Paquet expiré | Rejeté |
| Clé inconnue | Rejeté |
| Paquet tronqué | Rejeté |

Seul le paquet légitime est accepté. `tamper.py` modifie un bit d'un fichier de l'outbox pour tester le sens PC → téléphone.

## 🔐 Sécurité du dépôt

- **Ne jamais publier `secret.key`** (elle est dans le `.gitignore`).
- Utiliser uniquement un réseau Wi-Fi de confiance.

## ⚠️ Limites

- Communication en **HTTP sans TLS** : le jeton circule en clair.
- **Déni de service** non couvert.
- Rejeu **non détecté dans le sens PC → téléphone**.
- Les horloges du PC et du téléphone doivent différer de moins de 5 minutes.
- Clé copiée **manuellement** ; chiffrement en JavaScript, donc fichiers volumineux lents.

## 🔭 Perspectives

HTTPS (TLS), partage de la clé par QR code, chiffrement par blocs.

## 👩‍💻 Auteure

**Montaha Ben Aziz**, ingénieure en télécommunications et réseaux. Projet académique de cybersécurité.
