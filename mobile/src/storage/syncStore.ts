import { pullSync } from "../api/sync";
import { deletePeople, getSyncCursor, setSyncCursor, upsertPeople } from "./database";
import { getDeviceIdentity } from "./deviceIdentity";

export async function syncFromServer(apiBaseUrl: string): Promise<{
  downloaded: number;
  deleted: number;
  cursor: number;
  deviceId: string;
}> {
  const cursor = await getSyncCursor();
  const device = await getDeviceIdentity();
  const payload = await pullSync(apiBaseUrl, cursor, device.id, device.name);

  await upsertPeople(payload.people);
  await deletePeople(payload.deleted_person_ids);
  await setSyncCursor(payload.next_cursor);

  return {
    downloaded: payload.people.length,
    deleted: payload.deleted_person_ids.length,
    cursor: payload.next_cursor,
    deviceId: device.id,
  };
}
