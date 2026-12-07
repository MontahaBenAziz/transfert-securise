import React, { useEffect, useState } from "react";
import { View, Text, TextInput, Button, ScrollView, Alert, StyleSheet } from "react-native";
import * as DocumentPicker from "expo-document-picker";
import * as SecureStore from "expo-secure-store";
import * as Sharing from "expo-sharing";
import { File, Paths } from "expo-file-system";
import { buildPacket, openPacket, hexToBytes, apiToken } from "./lib/secure";

export default function App() {
  const [ip, setIp] = useState("192.168.11.104");
  const [keyHex, setKeyHex] = useState("");
  const [log, setLog] = useState([]);
  const [remote, setRemote] = useState([]);

  const addLog = (m) => setLog((l) => [m, ...l].slice(0, 20));

  useEffect(() => {
    SecureStore.getItemAsync("masterKey").then((k) => k && setKeyHex(k));
  }, []);

  const call = (path, opts = {}) =>
    fetch(`http://${ip.trim()}:5000${path}`, {
      ...opts,
      headers: { ...(opts.headers || {}), "X-Token": apiToken(hexToBytes(keyHex)) },
    });

  const saveKey = async () => {
    try {
      hexToBytes(keyHex);
      await SecureStore.setItemAsync("masterKey", keyHex.trim());
      addLog("Clé enregistrée.");
    } catch (e) { Alert.alert("Erreur", e.message); }
  };

  const sendFile = async () => {
    try {
      const master = hexToBytes(keyHex);
      const res = await DocumentPicker.getDocumentAsync({ copyToCacheDirectory: true });
      if (res.canceled) return;
      const asset = res.assets[0];
      const bytes = await new File(asset.uri).bytes();
      addLog("Chiffrement de " + asset.name + "…");
      const packet = buildPacket(bytes, asset.name, master);
      const r = await call("/upload", { method: "POST", body: packet });
      const j = await r.json().catch(() => ({ ok: false, error: "HTTP " + r.status }));
      addLog(j.ok ? "Envoyé et vérifié par le PC : " + j.name : "Refusé : " + j.error);
    } catch (e) { addLog("Erreur : " + e.message); }
  };

  const refresh = async () => {
    try {
      const r = await call("/outbox");
      if (!r.ok) throw new Error("HTTP " + r.status);
      setRemote(await r.json());
    } catch (e) { addLog("Erreur : " + e.message); }
  };

  const receive = async (name) => {
    try {
      const master = hexToBytes(keyHex);
      const r = await call("/download/" + encodeURIComponent(name));
      if (!r.ok) throw new Error("HTTP " + r.status);
      const packet = new Uint8Array(await r.arrayBuffer());
      const { filename, data } = openPacket(packet, master);
      const f = new File(Paths.cache, filename.split(/[\\/]/).pop());
      if (f.exists) f.delete();
      f.create();
      f.write(data);
      addLog("Reçu et vérifié : " + filename);
      await call("/done/" + encodeURIComponent(name), { method: "POST" });
      refresh();
      if (await Sharing.isAvailableAsync()) await Sharing.shareAsync(f.uri);
    } catch (e) { addLog("Erreur : " + e.message); }
  };

  return (
    <ScrollView contentContainerStyle={s.c}>
      <Text style={s.h}>Transfert sécurisé (AES-GCM)</Text>
      <Text>IP du PC</Text>
      <TextInput style={s.i} value={ip} onChangeText={setIp} autoCapitalize="none" keyboardType="numbers-and-punctuation" />
      <Text>Clé (64 caractères hex)</Text>
      <TextInput style={s.i} value={keyHex} onChangeText={setKeyHex} autoCapitalize="none" autoCorrect={false} secureTextEntry />
      <Button title="Enregistrer la clé" onPress={saveKey} />
      <View style={s.sp} />
      <Button title="Envoyer un fichier au PC" onPress={sendFile} />
      <View style={s.sp} />
      <Button title="Voir les fichiers du PC" onPress={refresh} />
      {remote.map((n) => (
        <Button key={n} title={"Recevoir : " + n} onPress={() => receive(n)} />
      ))}
      <View style={s.sp} />
      {log.map((l, i) => <Text key={i}>• {l}</Text>)}
    </ScrollView>
  );
}

const s = StyleSheet.create({
  c: { padding: 24, paddingTop: 60, gap: 8 },
  h: { fontSize: 22, fontWeight: "bold" },
  i: { borderWidth: 1, borderColor: "#999", padding: 8, borderRadius: 6 },
  sp: { height: 12 },
});