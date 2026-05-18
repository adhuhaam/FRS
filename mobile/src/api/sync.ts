export type SyncedPerson = {
  id: string;
  external_id: string | null;
  name: string;
  metadata: Record<string, unknown>;
  embedding: number[];
  embedding_model: string;
  embedding_provider: string;
  embedding_dimension: number;
  sync_version: number;
  updated_at: string;
};

export type SyncResponse = {
  server_version: number;
  next_cursor: number;
  people: SyncedPerson[];
  deleted_person_ids: string[];
};

export async function pullSync(
  apiBaseUrl: string,
  cursor: number,
  deviceId?: string,
  deviceName?: string,
): Promise<SyncResponse> {
  const url = new URL("/sync", apiBaseUrl);
  url.searchParams.set("cursor", String(cursor));
  if (deviceId) {
    url.searchParams.set("device_id", deviceId);
  }
  if (deviceName) {
    url.searchParams.set("device_name", deviceName);
  }

  const response = await fetch(url.toString());
  if (!response.ok) {
    throw new Error(`Sync failed with HTTP ${response.status}`);
  }

  return response.json() as Promise<SyncResponse>;
}
