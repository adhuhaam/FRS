export const EMBEDDING_MODEL = "ArcFace";
export const EMBEDDING_DIMENSION = 512;
export const DEFAULT_MATCH_THRESHOLD = 0.55;

export type LocalCandidate = {
  id: string;
  name: string;
  metadata: Record<string, unknown>;
  embedding: number[];
  embeddingModel: string;
};

export type MatchResult = {
  candidate: LocalCandidate;
  similarity: number;
};

function magnitude(vector: number[]): number {
  return Math.sqrt(vector.reduce((total, value) => total + value * value, 0));
}

export function cosineSimilarity(left: number[], right: number[]): number {
  if (left.length !== right.length) {
    throw new Error(`Embedding dimensions differ: ${left.length} vs ${right.length}`);
  }

  const leftMagnitude = magnitude(left);
  const rightMagnitude = magnitude(right);
  if (leftMagnitude === 0 || rightMagnitude === 0) {
    return 0;
  }

  const dotProduct = left.reduce((total, value, index) => total + value * right[index], 0);
  return dotProduct / (leftMagnitude * rightMagnitude);
}

export function findBestMatch(
  liveEmbedding: number[],
  candidates: LocalCandidate[],
  threshold = DEFAULT_MATCH_THRESHOLD,
): MatchResult | null {
  const compatibleCandidates = candidates.filter(
    (candidate) => candidate.embeddingModel === EMBEDDING_MODEL,
  );

  let bestMatch: MatchResult | null = null;
  for (const candidate of compatibleCandidates) {
    const similarity = cosineSimilarity(liveEmbedding, candidate.embedding);
    if (bestMatch === null || similarity > bestMatch.similarity) {
      bestMatch = { candidate, similarity };
    }
  }

  return bestMatch && bestMatch.similarity >= threshold ? bestMatch : null;
}
