import AsyncStorage from "@react-native-async-storage/async-storage";

const DEVICE_ID_KEY = "frs.deviceId";
const DEVICE_NAME_KEY = "frs.deviceName";

function createDeviceId(): string {
  return `device-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export async function getDeviceIdentity(): Promise<{ id: string; name: string }> {
  let id = await AsyncStorage.getItem(DEVICE_ID_KEY);
  if (!id) {
    id = createDeviceId();
    await AsyncStorage.setItem(DEVICE_ID_KEY, id);
  }

  const storedName = await AsyncStorage.getItem(DEVICE_NAME_KEY);
  const name = storedName ?? "FRS mobile device";
  return { id, name };
}
