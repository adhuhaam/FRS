import { pullSync } from "../api/sync";
import { deletePeople, getSyncCursor, setSyncCursor, upsertPeople } from "./database";

export async function syncFromServer(apiBaseUrl: string): Promise<{
  downloaded: number;
  deleted: number;
  cursor: number;
}> {
  const cursor = await getSyncCursor();
  const payload = await pullSync(apiBaseUrl, cursor);

  await upsertPeople(payload.people);
  await deletePeople(payload.deleted_person_ids);
  await setSyncCursor(payload.next_cursor);

  return {
    downloaded: payload.people.length,
    deleted: payload.deleted_person_ids.length,
    cursor: payload.next_cursor,
  };
}
