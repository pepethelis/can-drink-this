# Project: Can Drink This

## Overview

A beverage review blog (primarily energy drinks) built on Astro 7. Content is written in Markdown using Obsidian vault conventions. The site is deployed to GitHub Pages under `reviews.pepethelis.top`.

- **Framework**: Astro 7.4 (AstroPaper v7.2.1 baseline)
- **Node.js**: `>=22.23.4` (required by Astro 7; `bun --bun run …` works on an older Node)
- **Package manager**: Bun
- **Styling**: Tailwind CSS v4
- **Language**: TypeScript (strict)
- **Site URL**: `https://reviews.pepethelis.top`
- **Author**: pepethelis (Telegram: `@kallection`)
- **Site description**: "Ваші енергоси вже оглянуті" (Your energy drinks are already reviewed)

## Commands

All commands use **Bun** as the package manager.

```bash
bun run dev        # Dev server at localhost:4321
bun run build      # astro check + build + pagefind index + copy to public/
bun run preview    # Preview production build
bun run sync       # Regenerate Astro content collection types (run after schema changes)
bun run typecheck  # tsc --noEmit
bun run format     # Prettier (write); format:check only checks
bun run lint       # ESLint
```

There are no unit tests in this project. Type checking (`bun run typecheck`) and `astro check` (included in `build`) are the primary correctness checks.

Docker is also available: `docker compose up -d` runs the site on port 8080.

Build output goes to `dist/`. Pagefind search index is generated post-build and copied into `public/pagefind/`.

**Content is a separate repo.** The `Dockerfile` build fetches `src/data/{posts,reviews,assets,products}` from the `content` folder of `pepethelis/can-drink-this`'s `main` branch (replacing whatever is checked out locally) before building — matches the GitHub Pages publish workflow. It adds a cache-busting `ADD` of the GitHub commits API so the layer invalidates when the content repo changes. Local `src/data/` content is only a dev-time sample/placeholder.

## Commits

- Use [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): subject` — e.g. `feat(reviews): …`, `fix(og): …`, `perf(build): …`, `docs(agents): …`, `chore: …`
- Subject in English, imperative, lowercase, no trailing period; add a body when the reason is not obvious from the subject
- **No co-author trailer**: do not add `Co-Authored-By:` (or any other attribution) lines to commit messages
- Keep unrelated changes in separate commits (e.g. a bug fix found along the way gets its own `fix` commit)

## Features

- **Full-text search**: Pagefind (client-side, no server needed)
- **Dynamic OG images**: Auto-generated per post and review using Satori + resvg; reviews can include a product photo in the right panel
- **Client-side review filters**: `/reviews` renders all reviews with `data-*` attributes; `FilterBar.astro` + vanilla JS + `history.pushState` filters by category, author, type, brand, container, gas, can maker, sponsor (single-select), taste, color (multi-select, OR logic, comma-separated in URL), favorite and sugar-free (boolean toggles); secondary filters sit in a collapsible "More filters" panel
- **Stats/analytics page**: `/stats` uses React 19 (`@astrojs/react@7`) + Recharts 3.x for charts, scoped per category tab (all/own/friendly/subscribers): category, type, brand, author, sponsor, time, publication year/month, posting-gap, taste, container, sweetener, caffeine, alcohol, energy (kcal), sugars, gas, can maker, activity distributions
- **Comments**: Giscus (GitHub Discussions–backed), dynamically loaded
- **Dark/light mode**: CSS variable–based, persisted in `localStorage`
- **Reading progress bar**: `ReadingProgress.astro`, fixed top bar on review/post detail pages
- **Scheduled posts**: Posts with future `publishedAt` are hidden (with 15-min margin)
- **Obsidian integration**: Image and wiki-link syntax supported natively
- **RSS feed**: Available at `/rss.xml`
- **Sitemap**: Auto-generated, respects `SITE.showArchives`
- **Docker**: `docker-compose.yml` + `Dockerfile` for containerized builds (pulls content from the separate content repo — see above)

## Architecture

This is a customized fork of the [AstroPaper](https://github.com/satnaing/astro-paper) Astro blog theme, extended with a full **beverage review** system alongside the standard blog.

### Content authoring uses Obsidian conventions

The `src/data/` directory is an Obsidian vault. Two custom Remark plugins handle non-standard syntax:
- `src/utils/remark-obsidian-image.ts` — transforms `[[image.png]]` into standard image tags, resolving assets from `src/data/assets/<brand>/`
- `remark-wiki-link` + a custom `rewriteWikiLinks` rehype plugin — transforms `[[Note|alias]]` internal links

### Two content types

Both collections are defined in `src/content.config.ts` with Zod schemas in `src/schemas.ts`, loaded from Markdown via glob loaders:

- **`posts`** (`src/data/posts/`) — standard blog articles with a simple schema
- **`reviews`** (`src/data/reviews/`) — beverage reviews with a rich domain schema (brand, types, volume, caffeine, container, gas, can maker, nutrition, taste, sweeteners, availability, etc.)

### Remark plugins (Markdown processing)
- `remark-reading-time` — injects estimated reading time
- `remark-toc` — table of contents generation
- `remark-collapse` — collapsible sections
- `remark-obsidian-image` — custom: Obsidian image syntax `[[image.jpg]]`
- `remark-wiki-link` — Obsidian wiki links `[[Note|alias]]`
- `remark-spoiler` — custom: spoiler blocks
- Custom `rewriteWikiLinks` — remaps internal link URLs

### Markdown processor (Astro 7)

Astro 7's default Markdown processor is Sätteri, which ignores `remarkPlugins`/`rehypePlugins`. All plugins above are wired through `markdown.processor: unified({ ... })` from `@astrojs/markdown-remark` in `astro.config.ts` — add new remark/rehype plugins there. Astro still appends `rehypeHeadingIds` after the custom rehype plugins.

### Astro 7 compatibility notes

- `compressHTML: true` is set explicitly to keep Astro 5 whitespace handling; Astro 7's default `"jsx"` would drop spaces between inline elements on separate lines
- The Fira Code font (`fonts` in `astro.config.ts`) sets `subsets: ["latin", "cyrillic"]`: Astro 7 defaults to Latin only, and Ukrainian text then falls back to Courier New. `Layout.astro` preloads both subsets
- `z` is imported from `astro/zod` (the `astro:content` re-export is deprecated)
- Astro 7 puts `<Image>` responsive styles in `@layer astro.images`; `global.css` re-declares them unlayered so Tailwind height utilities on images don't override `height: auto` (keeps the pre-upgrade look)
- Satori 0.63 defaults to `box-sizing: content-box` and paints later absolute siblings on top: OG templates set `boxSizing: "border-box"` on every style and `position: "relative"` on the site card's front panel

### Build performance

- `experimental.parallelPrerender` renders pages on all CPU cores but one (works under Node and `bun --bun`). Full build: ~280s → ~95s on 8 cores
- `experimental.incrementalBuild` skips pages whose `cacheKey` and route code are unchanged; the cache (manifest + previous output, ~40 MB) lives in `node_modules/.astro/`. Warm build: ~23s
- Only the generated images return a `cacheKey` — `/reviews/*/index.png`, `/reviews/*/preview.jpg`, `/posts/*/index.png`, `/og/*.png` — built by `src/utils/imageCacheKey.ts` from the fields each image draws plus a content hash of the cover file (read via `fs`, so invisible to Astro's module graph). **When an OG template starts drawing a new field, add it to that route's `cacheKey`**
- HTML pages deliberately have no `cacheKey`: they depend on the whole collection (sidebar counts, related reviews, link previews) and on `Date.now()` via `postFilter`
- The `reviews` loader drops `digest`, so `entry.digest` is not available for reviews
- `astro build --force` ignores the cache; `astro build --timings` prints a per-phase report

### Images and the GitHub Pages size limit (1 GB)

Astro copies an image's **original** file into `dist/_astro` when code imports it with a query (`?url`) or reads `.src` on its `ImageMetadata` during render (the getter records it; `fsPath`, `width`, `height` don't). Originals of images that only get transformed are deleted after the build. Phone photos in `src/data/assets` are ~750 MB, so leaking them overflows the 1 GB Pages limit.

- `Gallery.astro` takes `ImageMetadata` (or strings resolved via a plain `import.meta.glob`, never `?url`) and renders `getImage()` webp: carousel at 640px tall, single image at 1600px wide with an 800/1600 `srcset`. SVG/GIF deliberately ship the original
- `ReviewDetails` / `PostDetails` pass the cover `ImageMetadata` to `<Gallery>`; the photo `og:image` fallback (only when `SITE.dynamicOgImage` is off) uses `getImage(... width 1200, jpg)`
- OG / preview generators and `imageCacheKey` locate the cover file via `resolveImageFilePath()` (`fsPath`, then the untracked raw src) in `src/utils/generateOgImages.ts`
- Known leftover: the eager image globs in cards/layouts emit *every* file in `src/data/assets`; files no review references (orphans in the vault, ~35 / ~50 MB) are never transformed, so Astro never deletes them
- Check after changes: `find dist/_astro -iname '*.jp*g' | wc -l` and `du -sh dist` on a build with the real content from `main`

### Rehype plugins (HTML processing)
Inline in `astro.config.ts`:
- Heading ids — gives `h2`–`h6` without an `id` a slugified one
- Link rewriting — prefixes internal links with the base path, resolves wiki links to review URLs and attaches `data-preview-*` attributes (title, summary, `/reviews/<slug>/preview.jpg` cover) used by `LinkPreviewCard.astro`

### Other integrations
- `@astrojs/react@7` (React 19) — React for `StatsCharts.tsx` (Recharts charts on `/stats`)
- `@astrojs/sitemap` — auto sitemap (filters archive pages)
- `@astrojs/rss` — RSS feed
- Shiki syntax highlighting — themes: `min-light` / `night-owl`
- `@shikijs/transformers` — diff, highlight, word-highlight notation
- Tailwind CSS v4 via Vite plugin

### Visibility / Filtering Logic

`src/utils/postFilter.ts` is the single source of truth for whether an entry appears in listings. It must be passed to every `getCollection()` call. Rules:

1. Must have `publishedAt` date
2. For `category === "власні огляди"`: status must NOT be `prebuild`, `to create` or `to enrich`
3. `publishedAt` must be within 15-minute scheduled margin of now
4. `hidden` must be `false`

In `DEV` mode, future-dated posts are shown. Always pass `postFilter` when fetching either collection for public pages.

## Content Collections

Defined in `src/content.config.ts` using glob loaders. Cross-field data checks live in the `reviews` schema's `.superRefine()`; a failing review stops `astro sync`/`build` with `InvalidContentEntryDataError` naming the file and field. `canManufacturer` without `container: can` is deliberately **not** checked (a few reviews still have it). Enums live in `src/schemas.ts`; the actual field-level schema (nullability, defaults) is defined inline in `content.config.ts`, not in `schemas.ts` — check both when changing a field.

### `reviews` collection

- **Source**: `src/data/reviews/**/*.md` — loaded by a custom `reviewsLoader` (wraps `glob`)
- **Category is derived from the subdirectory** — do NOT set `category` in frontmatter:
  - `src/data/reviews/own/` → `власні огляди`
  - `src/data/reviews/friendly/` → `дружні огляди`
  - `src/data/reviews/subscribers/` → `огляди від підписників`
  - (unmatched folder defaults to `власні огляди`)
- `categoryType` enum also has a `"пост"` value, unused by the reviews loader (reserved/legacy)
- **Statuses**: `prebuild` → `to create` → `to enrich` → `to publish` → `published` → `needs update` → `to update`

Key fields:

| Field | Type | Notes |
|---|---|---|
| `aliases` | string[] (min 1) | Display titles; first alias is primary title |
| `brand` | string, nullish | Free-form; uses `base/subline` format (e.g. `monster/ultra`). `brandType` enum in schemas.ts is a reference list only, not enforced |
| `types` | `beverageType` enum[] | Plural, multi-value field (was singular `type` — renamed). Values: `alco`, `beer`, `cider`, `ayran`, `coffee`, `energy`, `fizzy`, `juice`, `yogurt`, `kvass`, `kombucha`, `plant-based`, `radler`, `tea`, `water`, `pre-workout`, `other` |
| `manufacturer` | string, nullish | Free-form; `manufacturerType` enum in schemas.ts is a reference list only, not enforced on this field |
| `volume` | `volumeType` enum[], nullish | Predefined volumes in liters, `"2"`…`"0.06"` (22 values) — see `volumeType` in schemas.ts for the full list |
| `container` | `containerType` enum[], nullish | `can`, `glass`, `plastic`, `tetrapak` |
| `packager` | `packagerType` enum, nullish | Legacy, no review sets it any more; superseded by `canManufacturer` |
| `canManufacturer` | string[], nullish | Can maker(s): `canpack`, `amp`, `ball`, `bagpak`, `quality`, `crown`, `arnest`, `cpcans`. Only on cans; `[]` = not marked on the can. Display names in `src/utils/drinkFacts.ts` |
| `gas` | `gasType` enum[], nullish | `co2`, `n2`, `n2o`, `none` (= still). Can hold two values (Monster Nitro: `co2` + `n2o`); build fails if `none` is combined with another gas |
| `kcal` / `carbs` / `sugars` | number ≥ 0, nullish | Per 100 ml, may be fractional (`44.4`). Empty = not on the label — never treat it as 0. Build fails if `sugars > carbs` (when both are set) |
| `caffeine` | number (0–250), nullish | mg per 100 ml (shots reach 250) |
| `alco` | number (0–50), nullish | Alcohol % |
| `taste` | string[], nullish | Flavor descriptors |
| `sweeteners` | string[], nullish | |
| `availability` | 0–5, nullish | Rating for local store availability |
| `primaryColors` | string[], nullish | Package color descriptors |
| `favorite` | boolean, nullish | Whether it's a favourite drink |
| `category` | enum, default `власні огляди` | Derived from folder path — do not set in frontmatter |
| `author` | string, default `SITE.author` | Used for the author filter on `/reviews` and stats |
| `sponsor` | string[], nullish | Sponsor name(s); filterable on `/reviews` |
| `cover` | image, nullish | Product photo; supports Obsidian `[[image.jpg]]` syntax. **Not** called `ogImage` (that name is reserved for `posts`) |
| `gallery` | image[], nullish | |
| `createdAt` / `updatedAt` | date, nullish | `createdAt` feeds the "posting gap" / creation-activity stats |
| `publishedAt` | date, nullish | Required to be visible |
| `hidden` | boolean, optional | Excludes from all listings |
| `pinned` | boolean, optional | |
| `canonicalURL` | string, optional | |
| `externalUrl` | string, nullish | Rendered as an "External" link in the taxonomy section |
| `related` | string[], default `[]` | |
| `product` | string, nullish | Normalized product id; empty product fields of the review were filled from it (see `products` collection) |
| `contentTgPosts` | string[], optional | Telegram post embed URLs |

### `products` collection

- **Source**: `src/data/products/**/*.md` (vault `content/products/<brand>/<slug>.md`, copied by the publish workflow / Dockerfile when present; the folder may be empty). Design: `docs/products.md` in the content repo
- A product holds the label facts shared by several reviews of one drink (one recipe; a review of another market version overrides the fields that differ): the `productFacts` fields of the review schema plus `aliases`, `externalUrl` (brand page) and `listexUrls`. Same validation as reviews, including `sugars ≤ carbs`, but the schema is **strict**: an unknown key (typically a typo such as `caffein`) fails the build, because it would otherwise silently leave the fact empty on every linked review
- **Id** = file name stem, lowercased (`monster-juiced-viking-berry`); duplicate stems fail the build
- **Linking**: a review sets `product: "[[slug]]"` (also `[[slug|text]]`, `[[folder/slug.md]]` or a bare slug). The `reviews` loader wraps `parseData` and, before validation, fills every empty `PRODUCT_FIELDS` field (`src/utils/products.ts`) from the product — so `review.data` is already merged for every consumer (details page, filters, stats, OG images, cache keys). A non-empty review value overrides; lists are replaced whole; empty = YAML null / missing / blank (`[]` is a value). `review.data.product` becomes the normalized id
- A `product` link that does not resolve fails `astro sync`/`build`
- The loader reads product files directly (`readProducts()`), not via `getCollection("products")`, because it runs before the content layer is ready; the `products` collection only validates them. In `astro dev`, product edits reach reviews after a restart

### `posts` collection

- **Source**: `src/data/posts/**/*.md`
- Schema: `publishedAt`, `updatedAt`, `aliases`, `summary`, `author`, `pinned`, `hidden`, `canonicalURL`, `status`, `externalUrl`, `ogImage`, `gallery`, `related`
- Note `posts` uses `ogImage`; `reviews` uses `cover` for the equivalent field

## Pages & Routes

```
/                          → src/pages/index.astro              (post listing, pinned first)
/posts/[...page]           → paginated posts
/posts/[...slug]/          → single post
/posts/[...slug]/index.png → generated OG image (Satori + photo)
/reviews/                  → client-side filter page (all reviews, no pagination)
/reviews/[...page]         → paginated reviews (fallback / direct access)
/reviews/[...slug]/        → single review
/reviews/[...slug]/index.png → generated OG image (Satori + product photo)
/reviews/[...slug]/preview.jpg → small cover thumbnail for internal-link hover previews
/reviews/awaited           → reviews finished but awaiting publication elsewhere
/drinks/                   → drink directory, grouped by letter and brand
/stats                     → analytics charts (React + Recharts)
/archives/                 → archive listing (if SITE.showArchives)
/search                    → pagefind full-text search
/about                     → about.md
/rss.xml                   → RSS feed
/robots.txt                → auto-generated
/og.png                    → default OG image
/og/[slug].png             → generated OG image per listing/utility page
/404                       → not-found page
```

## Client-Side Filters (`/reviews`)

`src/pages/reviews/index.astro` renders all reviews at build time with `data-*` attributes and computes filter option maps server-side. `src/components/reviews/FilterBar.astro` renders the controls and owns all client-side filtering JS; sub-components are `FilterDropdown.astro`, `FilterBrandDropdown.astro`, `FilterMultiSelect.astro`, `FilterBoolToggle.astro` (all in `src/components/reviews/`).

- **Layout**: primary filters (category, author, type, brand) are always visible; the rest sit in a collapsed "More filters" panel (`MORE_KEYS` in the script). The button shows how many hidden filters are active, and the panel opens by itself whenever one is (it never auto-closes). Keep both rows inside `#filter-bar` — all event handlers delegate from it
- Dropdown triggers show the option's `data-label` (set by `FilterDropdown`'s `optionLabel`), falling back to the raw value
- **Single-select** (`SINGLE_KEYS`): category, author, type, brand, container, gas, canmaker (`canManufacturer`), sponsor — custom `<div class="dd-root">` dropdowns with solid CSS panels (no native `<select>` to avoid OS-rendered blur)
- **Multi-select** (`MULTI_KEYS`): taste, color, availability — checkbox dropdowns (`<div class="ms-root">`), OR matching, comma-separated in URL (e.g. `?taste=citrus,orange`). The availability control is temporarily commented out in `FilterBar.astro`; its filtering logic stays, so `?availability=` links still work
- **Boolean toggles** (`BOOL_KEYS`): favorite (`?favorite=1`), sugar-free (`?sugarfree=1`, matches `sugars === 0` only — reviews without `sugars` never match) — `FilterBoolToggle.astro`; its `icon` (optional, `null` for text-only), `activeLabel` and `badge` props set the button text and the active-chip value
- **Brand format**: `?brand=monster` matches all monster sub-brands (via `data-brand-base`); `?brand=monster/ultra` matches exactly (via `data-brand`). Brand groups are built server-side into `BrandGroup[]` (`src/types/reviews.ts`)
- **URL state**: `history.pushState` + `astro:page-load`/`popstate` events for Astro view transitions
- **Active filter badges**: chip row above results, per filter key, with a "clear all" button
- **Cross-filter availability**: options that would yield 0 results are disabled/dimmed (`dd-disabled` / `ms-disabled`)

## Drinks Directory (`/drinks`)

`src/pages/drinks/index.astro` lists every distinct drink reviewed on the site, one card per drink rather than per review. It fetches the `reviews` collection with `postFilter` only — **all three categories are included** (own, friendly and subscribers), so a drink reviewed solely by a subscriber still gets a card.

### Grouping (`src/utils/groupReviewsByDrink.ts`)

Reviews are merged into a `DrinkGroup` when they describe the same physical drink, even if different reviewers ordered their `aliases` differently:

- Match keys are every normalized alias plus the normalized filename stem (lowercased, whitespace-collapsed), plus `product:<id>` for reviews linked to a product (so differently named reviews of one product merge)
- Merging is transitive via union-find — A+B sharing an alias and B+C sharing a filename put all three in one group
- The **representative** review (source of title, cover and brand) is picked by `compareReviews`: own reviews first, then most recently updated/published. Subscriber and friendly reviews therefore never displace an own review's cover
- `aliases`, `types` are unioned across members; `cover` and `brand` fall back to the first member that has one
- `id` is the slugified title, de-duplicated with a `-2`, `-3` suffix on collision
- `letter` buckets the title's first character; non-alphabetic titles go to `#`
- Groups are returned sorted by title

### Rendering and filters

- `DrinkLetterSection.astro` — one section per letter. Inside it, *consecutive* drinks sharing a `brandBase` get a small brand heading (`data-brand-cluster`). This is cosmetic only and relies on titles already starting with the brand name; it does not re-sort
- `DrinkGroupCard.astro` — cover, title, brand/type line, secondary aliases, and one row per review linking to it with the author and date. A group with exactly one review makes the cover and title clickable shortcuts to it. Missing covers fall back to `default.png` when the representative is an own review and `default2.png` otherwise
- `DrinkFilterControls.astro` — owns all client-side filtering. Free-text search over title and aliases, plus a brand dropdown reusing `reviews/FilterBrandDropdown.astro`. Brand matching mirrors `/reviews`: `?brand=monster` matches the base, `?brand=monster/ultra` matches exactly
- Filtering hides empty letter sections, empty brand clusters and disables their letter-nav links; a result count and empty state are updated in the same pass
- The sticky alphabet nav uses an `IntersectionObserver` scroll-spy to highlight the section in view

## OG Image Generation

`src/utils/generateOgImages.ts` — Satori + resvg pipeline. Templates live in `src/utils/og-templates/` (`post.ts`, `review.ts`, `site.ts`).

- **Reviews**: `src/pages/reviews/[...slug]/index.png.ts` — dark-themed card with title, summary, category/type chips, product photo (right panel when `cover` present). Falls back to the post template on error
- **Posts**: `src/pages/posts/[...slug]/index.png.ts` — dark-themed card with title, summary, author, optional photo (uses `ogImage`)
- Images are resized to 480×630 JPEG q82 before base64 encoding into Satori SVG
- `src/utils/loadGoogleFont.ts` reads IBM Plex Mono (400/700) from `src/assets/fonts/` (OFL, see `OFL.txt`) once per process — no network. It used to fetch per-image subsets from Google Fonts; with `parallelPrerender` that flooded Google and a single `fetch failed` aborted CI builds. Emoji (`loadAdditionalAsset`) are still fetched from jsDelivr, failures are swallowed
- **Listing / utility pages**: `src/pages/og/[slug].png.ts` — one image per key of `PAGE_META` (`src/pageMeta.ts`), rendered with the site template and that page's own title/description
- Gated by `SITE.dynamicOgImage` flag

## Page Metadata (`src/pageMeta.ts`)

Pages without frontmatter (`/posts`, `/reviews`, `/reviews/awaited`, `/drinks`, `/stats`, `/archives`, `/search`, `/about`, `/404`) take their title and description from `PAGE_META`, and their OG image from `/og/<key>.png`. `paginatedMeta()` appends the page number so paginated routes do not share one title/description.

## Stats Page (`/stats`)

`src/pages/stats.astro` computes aggregate data server-side via `getReviewStats` (`src/utils/getReviewStats.ts`) — one scoped `ReviewStatsData` object per category (all/own/friendly/subscribers) — and passes them plus serialized raw review data to `<StatsCharts client:load />`. `getReviewStats` also accepts an optional second `creationReviews` arg (defaults to the same list) to compute creation-time vs. publish-time activity separately — `stats.astro` passes `allReviewsIncludingUnpublished` here so creation-activity charts include unpublished drafts.

`src/components/StatsCharts.tsx` — React component with:
- A category tab switcher (`CATEGORIES`: all/own/friendly/subscribers) that swaps which `ReviewStatsData` is charted
- `DonutChart` — category, author, type, sponsor, container, gas distributions
- `HBarChart` — brand, taste, sweetener, caffeine (mg), alcohol (%), can maker distributions, plus energy (kcal/100ml) and sugars (g/100ml) histograms. The histograms use fixed ranges from `bucketize()` in `getReviewStats.ts` (exact 0 gets its own bar) and skip reviews without the value; the Sugars card title shows the sugar-free count
- `TimeChart` — reviews over time, publication year/month, posting-gap (days between `createdAt` and `publishedAt`), creation activity
- Label-fact charts (container, sweetener, caffeine, alcohol, gas, can maker, kcal, sugars, sugar-free count) count **one entry per product** (`uniqueByProduct`): reviews linked to the same `product` count once; reviews without `product` count individually. Review/author/brand/taste/time counters stay per review
- New per-review fields used by the charts must also be added to `serializeReview` in `stats.astro`, because the author selector recomputes stats client-side from `rawReviews`
- `useTheme()` hook reads CSS vars on mount + `MutationObserver` on `data-theme` for dark mode reactivity
- Recharts 3.x: `fill` in data objects (not `<Cell>`); tooltip `color` must be set explicitly to prevent dark-mode black text

## Key Components

| Component | Purpose |
|---|---|
| `CardPost.astro` | Post card for listing pages |
| `CardReview.astro` | Review card with beverage-specific metadata |
| `StatsCharts.tsx` | React + Recharts analytics charts for `/stats` |
| `ReviewGrid.astro` | Grid wrapper for review cards |
| `RelatedReviews.astro` | Related reviews section on single review page |
| `Comments.astro` | Giscus comments (dynamically loaded) |
| `Gallery.astro` | Image gallery |
| `TgPost.astro` | Telegram post widget embed |
| `Pagination.astro` | Page navigation |
| `Header.astro` | Site header with navigation |
| `Footer.astro` | Site footer |
| `RightPanel.astro` | Sidebar panel |
| `Breadcrumb.astro` | Breadcrumb navigation |
| `BackButton.astro` | Back navigation (if `SITE.showBackButton`) |
| `ReadingProgress.astro` | Fixed top scroll-progress bar on review/post detail pages |
| `BackToTopButton.astro` | Floating back-to-top button |
| `LinkPreviewCard.astro` | Hover/focus preview card for internal review links (reads the links' `data-preview-*`) |
| `reviews/FilterBar.astro` | `/reviews` filter controls + all client-side filtering logic |
| `reviews/FilterDropdown.astro` | Single-select dropdown (category, author, type, container, gas, can maker, sponsor); optional `optionLabel` for display names |
| `reviews/FilterBrandDropdown.astro` | Single-select brand dropdown with base/sub-brand grouping |
| `reviews/FilterMultiSelect.astro` | Multi-select checkbox dropdown (taste, color; availability currently hidden) |
| `reviews/FilterBoolToggle.astro` | Boolean toggle (favorite, sugar-free) |
| `drinks/DrinkFilterControls.astro` | `/drinks` search + brand filter, letter nav, scroll-spy |
| `drinks/DrinkLetterSection.astro` | One alphabet section of `/drinks`, with cosmetic brand clusters |
| `drinks/DrinkGroupCard.astro` | One drink on `/drinks`, listing every review of it |

## Layouts

| Layout | Purpose |
|---|---|
| `Layout.astro` | Root HTML wrapper (head, scripts, OG) |
| `Main.astro` | Content container with max-width |
| `PostDetails.astro` | Single post view |
| `ReviewDetails.astro` | Single review view — includes taxonomy section above `BackToTopButton` |
| `AboutLayout.astro` | About page |

## ReviewDetails Taxonomy Section

`src/layouts/ReviewDetails.astro` renders a labeled taxonomy grid between the article content and `<BackToTopButton />`. Also renders `<ReadingProgress />` above the header, and an "External" link row (linking to `externalUrl`) when present.

- **Filterable fields** (accent-colored pill links → `/reviews?key=value`): category, type (`types`, per-value), brand, container (per-value), taste (per-value), color/primaryColors (per-value), gas (per-value, `?gas=`), can maker (`canManufacturer`, per-value, `?canmaker=`)
- **Info-only fields** (muted tags, no links): sweeteners, caffeine (`N mg/100ml`), energy / carbs / sugars (`N kcal|g/100ml`, plus a `≈ per-container` tag when the review lists exactly one volume), alcohol (`N%`), favourite (★), volume (`N L` per item), availability (`N / 5`), manufacturer, packager

## Content Authoring Notes

- Reviews are written in Obsidian and use its `[[image.png]]` and `[[Note|alias]]` syntax
- The `aliases` array (min 1 item) is used as display title — the first alias is the primary title
- `brand` uses `base/subline` format for sub-lines: `monster/ultra`, `redbull/edition`. The base (`monster`) is extracted for brand-group filtering
- Reviews use `cover` (not `ogImage`) for the product photo; it can reference an asset using Obsidian syntax and falls back to dynamic OG generation. Posts use `ogImage`
- The content repo also has `tags` (sometimes YAML `null`) and `listexUrls`; the schema ignores both. The old `package/*` tags were removed in favour of `canManufacturer`
- `AUTHORS` and `SPONSORS` (`src/constants.ts`) map author/sponsor names to profile links, used in `ReviewDetails.astro` byline and sponsor credit
- A review is only visible when: `publishedAt` is set, `hidden` is `false`, `status` is not `prebuild`/`to create`/`to enrich` (for own reviews), and publish time has passed
