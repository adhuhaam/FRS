import * as SQLite from "expo-sqlite";

import type { SyncedPerson } from "../api/sync";
import type { LocalCandidate } from "../recognition/embeddings";

const DATABASE_NAME = "frs.db";

type Database = Awaited<ReturnType<typeof SQLite.openDatabaseAsync>>;

let database: Database | null = null;

async function db(): Promise<Database> {
  if (!database) {
    database = await SQLite.openDatabaseAsync(DATABASE_NAME);
  }
  return database;
}

export async function initializeDatabase(): Promise<void> {
  const connection = await db();
  await connection.execAsync(`
    CREATE TABLE IF NOT EXISTS sync_state (
      id INTEGER PRIMARY KEY CHECK (id = 1),
      cursor INTEGER NOT NULL
    );

    INSERT OR IGNORE INTO sync_state (id, cursor) VALUES (1, 0);

    CREATE TABLE IF NOT EXISTS people (
      id TEXT PRIMARY KEY NOT NULL,
      external_id TEXT,
      name TEXT NOT NULL,
      metadata_json TEXT NOT NULL,
      embedding_json TEXT NOT NULL,
      embedding_model TEXT NOT NULL,
      embedding_provider TEXT NOT NULL,
      embedding_dimension INTEGER NOT NULL,
      sync_version INTEGER NOT NULL,
      updated_at TEXT NOT NULL
    );
  `);
}

export async function getSyncCursor(): Promise<number> {
  const connection = await db();
  const row = await connection.getFirstAsync<{ cursor: number }>(
    "SELECT cursor FROM sync_state WHERE id = 1",
  );
  return row?.cursor ?? 0;
}

export async function setSyncCursor(cursor: number): Promise<void> {
  const connection = await db();
  await connection.runAsync("UPDATE sync_state SET cursor = ? WHERE id = 1", cursor);
}

export async function upsertPeople(people: SyncedPerson[]): Promise<void> {
  const connection = await db();
  for (const person of people) {
    await connection.runAsync(
      `INSERT OR REPLACE INTO people (
        id,
        external_id,
        name,
        metadata_json,
        embedding_json,
        embedding_model,
        embedding_provider,
        embedding_dimension,
        sync_version,
        updated_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      person.id,
      person.external_id,
      person.name,
      JSON.stringify(person.metadata),
      JSON.stringify(person.embedding),
      person.embedding_model,
      person.embedding_provider,
      person.embedding_dimension,
      person.sync_version,
      person.updated_at,
    );
  }
}

export async function deletePeople(personIds: string[]): Promise<void> {
  const connection = await db();
  for (const personId of personIds) {
    await connection.runAsync("DELETE FROM people WHERE id = ?", personId);
  }
}

export async function getLocalCandidates(): Promise<LocalCandidate[]> {
  const connection = await db();
  const rows = await connection.getAllAsync<{
    id: string;
    name: string;
    metadata_json: string;
    embedding_json: string;
    embedding_model: string;
  }>("SELECT id, name, metadata_json, embedding_json, embedding_model FROM people");

  return rows.map((row) => ({
    id: row.id,
    name: row.name,
    metadata: JSON.parse(row.metadata_json) as Record<string, unknown>,
    embedding: JSON.parse(row.embedding_json) as number[],
    embeddingModel: row.embedding_model,
  }));
}
