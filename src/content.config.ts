import { defineCollection } from "astro:content";
import { z } from "astro/zod";
import { glob } from "astro/loaders";
import type { Loader } from "astro/loaders";
import { SITE } from "@/config";
import {
  beverageType,
  categoryType,
  containerType,
  gasType,
  packagerType,
  statusType,
  volumeType,
} from "./schemas";
import { PRODUCTS_PATH, applyProduct, readProducts } from "./utils/products";

export const REVIEWS_PATH = "src/data/reviews";
export const POSTS_PATH = "src/data/posts";

type CategoryValue = z.infer<typeof categoryType>;

// Maps subdirectory name → review category (category is not stored in frontmatter)
const FOLDER_CATEGORY: Record<string, CategoryValue> = {
  own: "власні огляди",
  friendly: "дружні огляди",
  subscribers: "огляди від підписників",
};

function reviewsLoader(): Loader {
  const inner = glob({ pattern: "**/[^_]*.md", base: `./${REVIEWS_PATH}` });
  return {
    name: "reviews-loader",
    load: async ctx => {
      // Proxy store.set so every write (initial load + watcher updates) gets
      // category injected from the folder path before hitting storage.
      // Drop digest to prevent the store's digest-equality early-return from
      // skipping the write.
      const originalSet = ctx.store.set.bind(ctx.store);
      // Fill empty product fields from the linked product (`product:
      // "[[slug]]"`) before validation, so every consumer (details page,
      // filters, stats, OG images) sees the merged facts. Products are read
      // once per load: in `astro dev` an edited product shows up on reviews
      // after a restart.
      const products = readProducts();
      const originalParseData = ctx.parseData;
      const parseData: typeof ctx.parseData = props =>
        originalParseData({
          ...props,
          data: applyProduct(
            props.data,
            products,
            props.filePath ?? props.id
          ) as typeof props.data,
        });
      ctx.store.set = entry => {
        const folder = entry.id.split("/")[0];
        const category: CategoryValue =
          FOLDER_CATEGORY[folder] ?? "власні огляди";
        const { digest: _digest, ...rest } = entry;
        return originalSet({ ...rest, data: { ...entry.data, category } });
      };
      await inner.load({ ...ctx, parseData });
    },
  };
}

// Drink facts from the label. Shared by reviews and products: a review
// inherits each empty one from its product.
const productFacts = {
  brand: z.string().nullish(), // custom field for drink brand
  types: z.array(beverageType), // custom field for drink type
  taste: z.array(z.string()).nullish(), // e.g. orange, tropical, citrus
  container: z.array(containerType).nullish(), // custom field for packaging type
  sweeteners: z.array(z.string()).nullish(), // e.g. sugar, aspartame, sucralose
  availability: z.number().min(0).max(5).nullish(), // 0-5 rating for availability in local stores
  primaryColors: z.array(z.string()).nullish(), // e.g. red, green, blue
  manufacturer: z.string().nullish(), // custom field for drink manufacturer
  caffeine: z.number().min(0).max(250).nullish(), // mg per 100ml
  alco: z.number().min(0).max(50).nullish(), // alcohol percentage
  volume: z.array(volumeType).nullish(), // liters
  packager: packagerType.nullish(), // legacy; superseded by canManufacturer
  gas: z
    .array(gasType)
    .refine(gas => !gas.includes("none") || gas.length === 1, {
      message: '"none" (still) cannot be combined with other gases',
    })
    .nullish(), // co2 / n2 / n2o / none (still)
  canManufacturer: z.array(z.string()).nullish(), // can maker(s); [] = not marked on the can

  // nutrition per 100 ml; empty = not on the label (never treat as 0)
  kcal: z.number().min(0).nullish(),
  carbs: z.number().min(0).nullish(),
  sugars: z.number().min(0).nullish(),
};

// "of which sugars" is part of total carbohydrates
const checkSugars = (
  data: { sugars?: number | null; carbs?: number | null },
  ctx: z.RefinementCtx
) => {
  if (data.sugars != null && data.carbs != null && data.sugars > data.carbs)
    ctx.addIssue({
      code: "custom",
      path: ["sugars"],
      message: `sugars (${data.sugars}) must not exceed carbs (${data.carbs})`,
    });
};

// Main reviews collection with rich custom fields set
const reviews = defineCollection({
  loader: reviewsLoader(),
  schema: ({ image }) =>
    z
      .object({
        // article metadata
        createdAt: z.date().nullish(),
        publishedAt: z.date().nullish(),
        updatedAt: z.date().nullish(),
        aliases: z.array(z.string()).min(1),
        summary: z.string().nullish(),
        category: categoryType.default("власні огляди"),
        author: z.string().default(SITE.author),
        sponsor: z.array(z.string()).nullish(),
        pinned: z.boolean().optional(),
        canonicalURL: z.string().optional(),
        hidden: z.boolean().optional(),
        status: statusType.default("prebuild"),
        cover: image().nullish(),
        gallery: z.array(image()).nullish(),

        // external links
        externalUrl: z.string().nullish(),
        contentTgPosts: z.array(z.string()).optional(),

        // product link; facts below may be inherited from it (see productFacts)
        product: z.string().nullish(),
        favorite: z.boolean().nullish(), // whether it's a favorite drink

        ...productFacts,

        // custom field for related content
        related: z.array(z.string()).nullish().default([]),
      })
      .superRefine(checkSugars),
});

// Simple articles collection with rich custom fields set
const posts = defineCollection({
  loader: glob({ pattern: "**/[^_]*.md", base: `./${POSTS_PATH}` }),
  schema: ({ image }) =>
    z.object({
      // article metadata
      publishedAt: z.date().nullish(),
      updatedAt: z.date().nullish(),
      aliases: z.array(z.string()).min(1),
      summary: z.string().optional(),
      author: z.string().default(SITE.author),
      pinned: z.boolean().optional(),
      hidden: z.boolean().optional(),
      canonicalURL: z.string().optional(),
      status: statusType.default("prebuild"),
      externalUrl: z.string().nullish(),
      // article media
      ogImage: image().optional(),
      gallery: z.array(image()).nullish().default([]),
      // custom fields
      related: z.array(z.string()).nullish().default([]),
    }),
});

// Products: label data shared by several reviews of one drink
// (content/products in the vault). Reviews read them via readProducts() in
// their loader; this collection only validates them.
// Strict: products are new and have a fixed template, so an unknown key is a
// typo (`caffein: 32`) that would otherwise silently leave the fact empty on
// every linked review. Reviews stay lenient (they carry `tags`,
// `availability_new` and other vault-only fields).
const products = defineCollection({
  loader: glob({ pattern: "**/[^_]*.md", base: `./${PRODUCTS_PATH}` }),
  schema: z
    .object({
      aliases: z.array(z.string()).nullish(),
      externalUrl: z.string().nullish(), // brand / product page
      listexUrls: z.array(z.string()).nullish(),
      ...productFacts,
      types: z.array(beverageType).nullish(),
    })
    .strict()
    .superRefine(checkSugars),
});

export const collections = { reviews, posts, products };
