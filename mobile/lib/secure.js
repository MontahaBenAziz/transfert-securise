import { gcm } from "@noble/ciphers/aes";
import { hkdf } from "@noble/hashes/hkdf";
import { hmac } from "@noble/hashes/hmac";
import { sha256 } from "@noble/hashes/sha256";
import { bytesToHex } from "@noble/hashes/utils";
import * as Crypto from "expo-crypto";

const enc = new TextEncoder();
const dec = new TextDecoder();

const VERSION = 1;
const HEADER_SIZE = 22;
const TAG_SIZE = 16;
const DIR_UP = 0x55;     // 'U'
const DIR_DOWN = 0x44;   // 'D'

export const hexToBytes = (hex) => {
  const clean = hex.trim().toLowerCase();
  if (!/^[0-9a-f]{64}$/.test(clean)) throw new Error("Clé invalide (64 caractères hex).");
  return Uint8Array.from(clean.match(/../g).map((b) => parseInt(b, 16)));
};

const deriveKey = (master) =>
  hkdf(sha256, master, enc.encode("SecureTransfer-v1"), enc.encode("AES-256-GCM"), 32);

export const apiToken = (master) =>
  bytesToHex(hmac(sha256, master, enc.encode("API-TOKEN")));

export function buildPacket(fileBytes, filename, master) {
  const name = enc.encode(filename);
  if (name.length > 255) throw new Error("Nom de fichier trop long.");

  const plain = new Uint8Array(2 + name.length + fileBytes.length);
  new DataView(plain.buffer).setUint16(0, name.length);
  plain.set(name, 2);
  plain.set(fileBytes, 2 + name.length);

  const nonce = Crypto.getRandomBytes(12);
  const header = new Uint8Array(HEADER_SIZE);
  const dv = new DataView(header.buffer);
  dv.setUint8(0, VERSION);
  dv.setUint8(1, DIR_UP);
  dv.setBigUint64(2, BigInt(Math.floor(Date.now() / 1000)));
  header.set(nonce, 10);

  const sealed = gcm(deriveKey(master), nonce, header).encrypt(plain);

  const packet = new Uint8Array(HEADER_SIZE + sealed.length);
  packet.set(header, 0);
  packet.set(sealed, HEADER_SIZE);
  return packet;
}

export function openPacket(packet, master) {
  if (packet.length < HEADER_SIZE + TAG_SIZE + 2) throw new Error("Paquet invalide.");

  const header = packet.slice(0, HEADER_SIZE);
  const dv = new DataView(header.buffer);
  if (dv.getUint8(0) !== VERSION || dv.getUint8(1) !== DIR_DOWN) {
    throw new Error("Paquet invalide (version ou direction).");
  }
  const nonce = header.slice(10, 22);

  let plain;
  try {
    plain = gcm(deriveKey(master), nonce, header).decrypt(packet.slice(HEADER_SIZE));
  } catch {
    throw new Error("ALERTE : fichier modifié ou authentification échouée ! Déchiffrement bloqué.");
  }

  const nameLen = new DataView(plain.buffer, plain.byteOffset).getUint16(0);
  const filename = dec.decode(plain.slice(2, 2 + nameLen));
  return { filename, data: plain.slice(2 + nameLen) };
}