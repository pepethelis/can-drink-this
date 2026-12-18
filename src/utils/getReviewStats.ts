import { canManufacturerLabel, gasLabel } from "@/utils/drinkFacts";

export type ReviewItem = {
  data: {
    category: string;
    author: string;
    product?: string | null;
    brand?: string | null;
    sponsor?: string[] | null;
    types?: string[] | null;
    taste?: string[] | null;
    container?: string[] | null;
    sweeteners?: string[] | null;
    caffeine?: number | null;
    alco?: number | null;
    gas?: string[] | null;
    canManufacturer?: string[] | null;
    kcal?: number | null;
    sugars?: number | null;
    favorite?: boolean | null;
    publishedAt?: Date | string | null;
    createdAt?: Date | string | null;
  };
};

export type ReviewStatsData = {
  totalReviews: number;
  favoritesCount: number;
  brandsCount: number;
  sponsoredCount: number;
  categoryData: [string, number][];
  authorData: [string, number][];
  typeData: [string, number][];
  brandData: [string, number][];
  timeData: [string, number][];
  publicationYearData: [string, number][];
  publicationMonthData: [string, number][];
  postingGapData: [string, number][];
  tasteData: [string, number][];
  containerData: [string, number][];
  sweetenerData: [string, number][];
  caffeineDistData: [string, number][];
  alcoData: [string, number][];
  gasData: [string, number][];
  canManufacturerData: [string, number][];
  kcalData: [string, number][];
  sugarsData: [string, number][];
  /** Reviews with `sugars === 0`; reviews without the value are not counted. */
  sugarFreeCount: number;
  activityData: [string, number][];
  creationActivityData: [string, number][];
  sponsorData: [string, number][];
};

function countValues(
  reviews: ReviewItem[],
  getValues: (review: ReviewItem) => string[]
) {
  const counts = new Map<string, number>();
  for (const review of reviews)
    for (const value of getValues(review))
      counts.set(value, (counts.get(value) ?? 0) + 1);
  return [...counts.entries()].sort((a, b) => b[1] - a[1]);
}

/**
 * Histogram over fixed ranges, kept in range order (not by count). Exactly 0
 * gets its own bar; a value v lands in the first range with v <= edge.
 * Missing values are skipped: an empty field means "not on the label", not 0.
 */
function bucketize(
  values: (number | null | undefined)[],
  edges: number[]
): [string, number][] {
  const labels = [
    "0",
    ...edges.map((edge, i) => `${i === 0 ? 0 : edges[i - 1]}–${edge}`),
    `${edges[edges.length - 1]}+`,
  ];
  const counts = labels.map(() => 0);
  let any = false;
  for (const v of values) {
    if (v == null) continue;
    any = true;
    if (v === 0) counts[0]++;
    else {
      const i = edges.findIndex(edge => v <= edge);
      counts[i === -1 ? labels.length - 1 : i + 1]++;
    }
  }
  if (!any) return [];
  return labels.map((label, i): [string, number] => [label, counts[i]]);
}

/**
 * One entry per drink for label-fact charts: reviews linked to the same
 * product count once (the first one wins), so a drink with three reviews does
 * not weigh three times. Reviews without `product` count individually.
 */
function uniqueByProduct(reviews: ReviewItem[]): ReviewItem[] {
  const seen = new Set<string>();
  return reviews.filter(review => {
    const product = review.data.product;
    if (!product) return true;
    if (seen.has(product)) return false;
    seen.add(product);
    return true;
  });
}

function toDate(d: Date | string | null | undefined): Date | null {
  if (!d) return null;
  const date = d instanceof Date ? d : new Date(d);
  return isNaN(date.getTime()) ? null : date;
}

function dateKey(date: Date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

export default function getReviewStats(
  reviews: ReviewItem[],
  creationReviews: ReviewItem[] = reviews
): ReviewStatsData {
  const brandName = (review: ReviewItem) => {
    const brand = review.data.brand;
    return brand?.includes("/") ? brand.slice(0, brand.indexOf("/")) : brand;
  };
  const brands = new Set(reviews.map(brandName).filter(Boolean));
  // Label facts (container, sweeteners, caffeine, alcohol, gas, can maker,
  // kcal, sugars) are counted per product; review/author counters stay per
  // review.
  const drinks = uniqueByProduct(reviews);
  const sponsorData = countValues(reviews, review => review.data.sponsor ?? []);
  const categoryData = countValues(reviews, review => [review.data.category]);
  const authorData = countValues(reviews, review => [review.data.author]);
  const typeData = countValues(reviews, review => review.data.types ?? []);
  const brandData = countValues(reviews, review => {
    const brand = brandName(review);
    return brand ? [brand] : [];
  }).slice(0, 15);
  const tasteData = countValues(
    reviews,
    review => review.data.taste ?? []
  ).slice(0, 15);
  const containerData = countValues(
    drinks,
    review => review.data.container ?? []
  );

  const sweetenerMap = new Map<string, number>();
  for (const [value, count] of countValues(
    drinks,
    review => review.data.sweeteners ?? []
  )) {
    const lowerValue = value.toLowerCase();
    const key = lowerValue.includes("juice")
      ? "juice"
      : lowerValue.includes("extract")
        ? "extract"
        : value;
    sweetenerMap.set(key, (sweetenerMap.get(key) ?? 0) + count);
  }

  const caffeineMap = new Map<string, number>();
  const alcoMap = new Map<string, number>();
  const monthMap = new Map<string, number>();
  const publicationYearMap = new Map<string, number>();
  const publicationMonthMap = new Map<number, number>();
  const activityMap = new Map<string, number>();
  const postingGapMap = new Map<string, { totalDays: number; count: number }>();
  for (const review of drinks) {
    const caffeineKey =
      review.data.caffeine != null ? `${review.data.caffeine} mg` : "UNKNOWN";
    caffeineMap.set(caffeineKey, (caffeineMap.get(caffeineKey) ?? 0) + 1);
    const alcoKey =
      review.data.alco != null && review.data.alco !== 0
        ? `${review.data.alco}%`
        : "No alcohol";
    alcoMap.set(alcoKey, (alcoMap.get(alcoKey) ?? 0) + 1);
  }
  for (const review of reviews) {
    const publishedAt = toDate(review.data.publishedAt);
    if (publishedAt) {
      const key = dateKey(publishedAt);
      const month = key.slice(0, 7);
      monthMap.set(month, (monthMap.get(month) ?? 0) + 1);
      const year = String(publishedAt.getFullYear());
      publicationYearMap.set(year, (publicationYearMap.get(year) ?? 0) + 1);
      const monthNumber = publishedAt.getMonth();
      publicationMonthMap.set(
        monthNumber,
        (publicationMonthMap.get(monthNumber) ?? 0) + 1
      );
      activityMap.set(key, (activityMap.get(key) ?? 0) + 1);
      const createdAt = toDate(review.data.createdAt);
      if (createdAt) {
        const current = postingGapMap.get(month) ?? { totalDays: 0, count: 0 };
        postingGapMap.set(month, {
          totalDays:
            current.totalDays +
            (publishedAt.getTime() - createdAt.getTime()) / 86400000,
          count: current.count + 1,
        });
      }
    }
  }

  const timeData: [string, number][] = [];
  if (monthMap.size > 0) {
    const keys = [...monthMap.keys()].sort();
    const current = new Date(`${keys[0]}-01`);
    const end = new Date(`${keys[keys.length - 1]}-01`);
    while (current <= end) {
      const key = `${current.getFullYear()}-${String(current.getMonth() + 1).padStart(2, "0")}`;
      timeData.push([key, monthMap.get(key) ?? 0]);
      current.setMonth(current.getMonth() + 1);
    }
  }

  const creationMap = new Map<string, number>();
  for (const review of creationReviews) {
    const createdAt = toDate(review.data.createdAt);
    if (createdAt) {
      const key = dateKey(createdAt);
      creationMap.set(key, (creationMap.get(key) ?? 0) + 1);
    }
  }

  return {
    totalReviews: reviews.length,
    favoritesCount: reviews.filter(review => review.data.favorite).length,
    brandsCount: brands.size,
    sponsoredCount: reviews.reduce(
      (count, review) => count + (review.data.sponsor?.length ?? 0),
      0
    ),
    categoryData,
    authorData,
    typeData,
    brandData,
    timeData,
    publicationYearData: [...publicationYearMap.entries()].sort(([a], [b]) =>
      a.localeCompare(b)
    ),
    publicationMonthData: [...publicationMonthMap.entries()]
      .sort(([a], [b]) => a - b)
      .map(([month, count]) => [
        new Date(2000, month, 1).toLocaleDateString("en", { month: "short" }),
        count,
      ]),
    postingGapData: [...postingGapMap.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([key, value]) => [key, value.totalDays / value.count]),
    tasteData,
    containerData,
    sweetenerData: [...sweetenerMap.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 12),
    caffeineDistData: [...caffeineMap.entries()].sort((a, b) => b[1] - a[1]),
    alcoData: [...alcoMap.entries()].sort((a, b) => b[1] - a[1]),
    gasData: countValues(drinks, review =>
      (review.data.gas ?? []).map(gasLabel)
    ),
    canManufacturerData: countValues(drinks, review =>
      (review.data.canManufacturer ?? []).map(canManufacturerLabel)
    ),
    kcalData: bucketize(
      drinks.map(review => review.data.kcal),
      [10, 20, 30, 40, 50]
    ),
    sugarsData: bucketize(
      drinks.map(review => review.data.sugars),
      [2.5, 5, 7.5, 10, 12.5]
    ),
    sugarFreeCount: drinks.filter(review => review.data.sugars === 0).length,
    activityData: [...activityMap.entries()].sort(([a], [b]) =>
      a.localeCompare(b)
    ),
    creationActivityData: [...creationMap.entries()].sort(([a], [b]) =>
      a.localeCompare(b)
    ),
    sponsorData,
  };
}
