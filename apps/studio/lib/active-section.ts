export function selectMostVisible(ratios: Record<string, number>): string | null {
  let bestId: string | null = null;
  let bestRatio = 0;

  for (const [id, ratio] of Object.entries(ratios)) {
    if (ratio > bestRatio) {
      bestRatio = ratio;
      bestId = id;
    }
  }

  return bestId;
}
