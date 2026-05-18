import { EMBEDDING_MODEL } from "./embeddings";

export type FaceCrop = {
  uri: string;
  width: number;
  height: number;
};

export async function generateLiveEmbedding(_: FaceCrop): Promise<number[]> {
  throw new Error(
    `No on-device model is bundled yet. Add a TensorFlow Lite/Core ML ${EMBEDDING_MODEL} ` +
      "model here so mobile embeddings match backend registration embeddings.",
  );
}
