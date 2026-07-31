import { ComparisonStats } from "../api/client";

export type MeanDirection = "higher" | "lower" | "same" | "unavailable";

export function compareMeanDirection(
  event: Pick<ComparisonStats, "mean">,
  baseline: Pick<ComparisonStats, "mean">,
): MeanDirection {
  if (event.mean === null || baseline.mean === null) {
    return "unavailable";
  }
  if (event.mean > baseline.mean) {
    return "higher";
  }
  if (event.mean < baseline.mean) {
    return "lower";
  }
  return "same";
}
