import { useEffect, useState } from "react";
import { Button, SafeAreaView, StyleSheet, Text, View } from "react-native";
import Constants from "expo-constants";

import { findBestMatch } from "./src/recognition/embeddings";
import { initializeDatabase, getLocalCandidates } from "./src/storage/database";
import { syncFromServer } from "./src/storage/syncStore";

const apiBaseUrl =
  (Constants.expoConfig?.extra?.apiBaseUrl as string | undefined) ?? "http://localhost:8000";

export default function App() {
  const [status, setStatus] = useState("Initializing local database...");
  const [candidateCount, setCandidateCount] = useState(0);

  useEffect(() => {
    initializeDatabase()
      .then(refreshCandidates)
      .then(() => setStatus("Ready for sync and offline matching."))
      .catch((error: Error) => setStatus(error.message));
  }, []);

  async function refreshCandidates() {
    const candidates = await getLocalCandidates();
    setCandidateCount(candidates.length);
  }

  async function handleSync() {
    try {
      setStatus("Syncing registered faces...");
      const result = await syncFromServer(apiBaseUrl);
      await refreshCandidates();
      setStatus(
        `Synced ${result.downloaded} updated and ${result.deleted} deleted people. Cursor ${result.cursor}. Device ${result.deviceId}.`,
      );
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Sync failed");
    }
  }

  async function handleOfflineRecognitionSmokeTest() {
    const candidates = await getLocalCandidates();
    if (candidates.length === 0) {
      setStatus("No local embeddings yet. Register a person on the backend, then sync.");
      return;
    }

    const simulatedLiveEmbedding = candidates[0].embedding;
    const match = findBestMatch(simulatedLiveEmbedding, candidates);
    setStatus(match ? `Matched ${match.candidate.name}` : "No local match");
  }

  return (
    <SafeAreaView style={styles.screen}>
      <View style={styles.card}>
        <Text style={styles.title}>FRS Edge Recognition</Text>
        <Text style={styles.description}>
          Railway registers faces and syncs embeddings. This device stores them locally and matches
          offline.
        </Text>
        <Text style={styles.status}>Local people: {candidateCount}</Text>
        <Text style={styles.status}>{status}</Text>
        <View style={styles.actions}>
          <Button title="Sync from Railway API" onPress={handleSync} />
          <Button title="Test offline matcher" onPress={handleOfflineRecognitionSmokeTest} />
        </View>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    justifyContent: "center",
    padding: 24,
    backgroundColor: "#0f172a",
  },
  card: {
    gap: 16,
    padding: 24,
    borderRadius: 16,
    backgroundColor: "#ffffff",
  },
  title: {
    fontSize: 24,
    fontWeight: "700",
  },
  description: {
    fontSize: 16,
    lineHeight: 22,
    color: "#334155",
  },
  status: {
    fontSize: 14,
    color: "#475569",
  },
  actions: {
    gap: 12,
  },
});
