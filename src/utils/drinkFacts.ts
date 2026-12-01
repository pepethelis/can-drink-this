// Display helpers for the label facts stored on reviews: gas, can maker,
// nutrition. Data keeps only the keys; these maps give readable names.

export const GAS_LABELS: Record<string, string> = {
  co2: "CO₂",
  n2: "N₂",
  n2o: "N₂O",
  none: "still",
};

export const CAN_MANUFACTURER_LABELS: Record<string, string> = {
  canpack: "Canpack",
  amp: "Ardagh (AMP)",
  ball: "Ball",
  bagpak: "BagPak",
  quality: "Quality Pack",
  crown: "Crown",
  arnest: "Arnest",
  cpcans: "CPcans",
};

export const gasLabel = (key: string) => GAS_LABELS[key] ?? key;
export const canManufacturerLabel = (key: string) =>
  CAN_MANUFACTURER_LABELS[key] ?? key;

/** Trims float noise and trailing zeros: 11.630000001 → "11.63", 51 → "51". */
export function formatAmount(value: number, maxDecimals = 2): string {
  return String(Number(value.toFixed(maxDecimals)));
}

/**
 * Value per whole container, from a per-100 ml value and a volume in litres.
 * Only computed for a single known volume; several volumes are ambiguous.
 */
export function perContainer(
  per100ml: number,
  volumes: readonly string[] | null | undefined
): { amount: number; volume: string } | null {
  if (!volumes || volumes.length !== 1) return null;
  const litres = Number(volumes[0]);
  if (!Number.isFinite(litres) || litres <= 0) return null;
  return { amount: per100ml * litres * 10, volume: volumes[0] };
}
