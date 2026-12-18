import fs from "node:fs";
import path from "node:path";
import { parse as parseYaml } from "yaml";

/**
 * Products: label data shared by several reviews of the same drink (one market
 * version / recipe). A review points at one with `product: "[[slug]]"` and
 * inherits every field below that it leaves empty. See `docs/products.md` in
 * the content repo.
 *
 * This module runs inside `content.config.ts` (before Astro's content layer is
 * ready), so it reads the product files directly instead of going through
 * `getCollection("products")`. The `products` collection still exists to
 * validate them.
 */

export const PRODUCTS_PATH = "src/data/products";

/**
 * Fields a review inherits from its product. A review's own non-empty value
 * always wins (override); lists are replaced whole, never merged.
 * `externalUrl` is deliberately absent: on a review it is the Telegram post,
 * on a product the brand's page.
 */
export const PRODUCT_FIELDS = [
  "brand",
  "types",
  "manufacturer",
  "container",
  "volume",
  "caffeine",
  "kcal",
  "carbs",
  "sugars",
  "sweeteners",
  "gas",
  "canManufacturer",
  "alco",
  "listexUrls",
  "primaryColors",
  "availability",
  "taste",
] as const;

export type ProductData = Record<string, unknown>;

/** Empty = YAML null / missing / blank string. `[]` is a real value. */
export const isEmptyValue = (value: unknown) =>
  value === null ||
  value === undefined ||
  (typeof value === "string" && value.trim() === "");

/** Product id = file name stem, lowercased (`monster-juiced-viking-berry`). */
export const productIdFromPath = (filePath: string) =>
  path.basename(filePath).replace(/\.md$/i, "").trim().toLowerCase();

/**
 * `"[[slug]]"`, `"[[slug|text]]"`, `"[[folder/slug.md]]"`, `"slug"` → `slug`.
 * Returns null for an empty reference.
 */
export const normalizeProductRef = (ref: unknown): string | null => {
  if (typeof ref !== "string") return null;
  let value = ref.trim();
  const wiki = value.match(/^\[\[([^\]]*)\]\]$/);
  if (wiki) value = wiki[1];
  value = value.split("|")[0].split("#")[0].trim();
  if (!value) return null;
  return productIdFromPath(value);
};

const FRONTMATTER = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/;

const walk = (dir: string): string[] => {
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) return walk(full);
    return entry.isFile() &&
      /\.md$/i.test(entry.name) &&
      !entry.name.startsWith("_")
      ? [full]
      : [];
  });
};

/**
 * Reads every product's frontmatter, keyed by product id. Fails on two
 * products with the same id: a review link would be ambiguous.
 */
export const readProducts = (
  root = path.resolve(PRODUCTS_PATH)
): Map<string, ProductData> => {
  const products = new Map<string, ProductData>();
  const sources = new Map<string, string>();
  for (const file of walk(root)) {
    const id = productIdFromPath(file);
    const previous = sources.get(id);
    if (previous)
      throw new Error(
        `Duplicate product id "${id}": ${previous} and ${file}. Product file names must be unique.`
      );
    const match = fs.readFileSync(file, "utf8").match(FRONTMATTER);
    const data = match ? (parseYaml(match[1]) ?? {}) : {};
    if (typeof data !== "object" || Array.isArray(data))
      throw new Error(`Product ${file}: frontmatter must be a YAML mapping`);
    sources.set(id, file);
    products.set(id, data as ProductData);
  }
  return products;
};

/**
 * Fills a review's empty product fields from its product and normalizes
 * `product` to the product id. Reviews without `product` are returned as is.
 * Throws when the product does not exist: better to fail the build than to
 * show a review with silently missing facts.
 */
export const applyProduct = (
  data: Record<string, unknown>,
  products: Map<string, ProductData>,
  source: string
): Record<string, unknown> => {
  if (isEmptyValue(data.product)) return { ...data, product: null };
  const id = normalizeProductRef(data.product);
  const product = id ? products.get(id) : undefined;
  if (!id || !product)
    throw new Error(
      `Review ${source}: product ${JSON.stringify(data.product)} not found in ${PRODUCTS_PATH}`
    );
  const merged: Record<string, unknown> = { ...data, product: id };
  for (const field of PRODUCT_FIELDS)
    if (isEmptyValue(merged[field]) && !isEmptyValue(product[field]))
      merged[field] = product[field];
  return merged;
};
