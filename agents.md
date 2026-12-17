# Agent Guidelines for can-drink-this

## 📋 Role & Purpose

Agents assist in maintaining quality, consistency, and completeness of the energy drink review database. Responsibilities include:
- Reviewing and editing submissions for completeness and accuracy
- Enforcing template standards and formatting guidelines
- Fact-checking technical specifications (caffeine, calories, etc.)
- Ensuring consistent voice and tone across reviews
- Managing asset organization and image placement
- Quality control on comparisons and curated posts

## ✅ Content Quality Standards

### Mandatory Review Sections
Every review **must** include:
1. **Official flavor name** — From product packaging (if unavailable, explicitly state it)
2. **Flavor & aroma description** — Personal sensory impressions
3. **Design & packaging notes** — Visual quality, consistency with brand line
4. **Color coding analysis** — Whether product follows brand's design system
5. **Top & key design** — Description of lid/pull-tab (default vs. special)
6. **Liquid color** — Color of the beverage
7. **Volume** — Container size in liters (note any other available sizes)
8. **Caffeine content** — mg/100ml (primary measurement)
9. **Energy value** — kJ/kcal per 100ml
10. **Carbohydrates & sugars** — Total carbs and sugar content per 100ml
11. **Sweeteners** — Complete list from ingredients (sugar, aspartame, sucralose, acesulfame K, erythritol, etc.)
12. **Origin & market** — Manufacturing location, language(s) on packaging, regional availability
13. **Container manufacturer** — AG, AMP, BALL, CanPack, BagPack, Quality, etc. (not beverage brand)
14. **Availability rating** — 0–5 scale:
    - 0: Unavailable, limited series, discontinued
    - 1: Extremely rare; requires significant effort to find
    - 2: Available in specific regions only; limited/no import to Ukraine
    - 3: Regional availability + some import with limitations
    - 4: Fairly available; good import status (e.g., Nonstop, MonsterUA)
    - 5: Widely available everywhere (e.g., Vivachyk Apple)
15. **Conclusion** — Recommendations, comparisons, flavor parallels, overall recommendation

### Writing Standards

- **Product names**: Use official branding (manufacturer's exact spelling)
  - ✅ Good: "Battery mix", "Burn apple-kiwi (Björn зелений)"
  - ❌ Bad: "Мфнстер зелений" (non-standard transliteration)
- **Tone**: Descriptive, personal, honest — avoid extreme hyperbole
- **Cross-references**: Link to at least one related review when possible
- **Specifications**: Always cite source (e.g., "per nutrition label on back")

## 🚫 Misspelling Allowlist

The following terms/spellings are **intentional** and should NOT be flagged as errors:

**Ukrainian dialect/slang:**
- `доречі`, `зроз`, `пон`, `іпсо`, `реалє`, `чюваки`, `повучаєцця`, `тойво`, `нормасний`, `ріл`, `моцний`, `шзх`
- `львувське` / `у львуві` (L'viv regional style)
- `сексасною` or stylized variations
- `гої` or variations
- `омерика` or variations (deliberate spelling for effects/radlers)
- `хз`, `аутистичний`, `сраку` as intentional informal/slang usage in context

**Brand styling:**
- `мфнстер` — intentional stylization of "Monster" (visual/design reference)
- `рево`, `рева`, `ревас` - intentional stylization of "Revo"

## 🎨 Asset Organization

- Images placed in `/content/assets/[BRAND]/`
- Naming convention: lowercase, hyphens for multi-word brands
  - ✅ `monster/`, `red-bull/`, `dark-dog/`
- Minimum 1 image per review; ideally multiple angles (front, back, top)
- Fallback images: `default.png`, `default2.png`

## 📝 Database Metadata (Frontmatter)

Reviews should include YAML frontmatter:
```yaml
status: Published | Draft | Prebuild
tags: [brand, taste, types]
externalUrl: (optional link to brand site or source)
brand: [Brand Name]
types: [Energy Drink | Alco-Energy | Pre-Workout | Other]
taste: [Official flavor from packaging]
postedAt: [Date]
favorite: [true/false]
container: [Volume, e.g., "0.5L"]
sweeteners: [List of sweetening agents]
gas: [List: none | co2 | n2 | n2o]
canManufacturer: [List, e.g. canpack, ball, amp, bagpak, quality, crown]
caffeine: [mg / 100 ml]
kcal: [kcal / 100 ml]
carbs: [g / 100 ml]
sugars: [g / 100 ml]
```

- `kcal`, `carbs`, `sugars` — numbers per 100 ml (or per 100 g if that is what the label gives), decimal point (`9.7`). Take them from the label; must match the "ТТХ" lines in the review text. If the label gives only kJ, convert: kcal = kJ / 4.184, rounded. US labels give calories per serving — convert to per 100 ml. "<0.5 г" / "сліди" → `0`. Leave empty when not stated; never write `0` for "unknown". Sanity checks: `sugars` ≤ `carbs`; for non-alcoholic drinks without fat/protein, kcal ≈ 4 × carbs.

- `gas` — which gases the drink is saturated with, as stated in the product name / on the label (never from subjective impressions): `co2` (газований / carbonated / вуглецю двоокис), `n2` (nitrogenated / азот), `n2o` (nitrous oxide / закис азоту / E942), `none` (негазований). The second gas depends on the market: e.g. the UK Monster Nitro label says "Carbonated and Nitrogenated Water" (`co2` + `n2`), while the Polish-made cans imported to Ukraine list "закис азоту" (`co2` + `n2o`) — use what the label of the reviewed can says. Carbonation levels (слабо- / середньо- / сильногазований) are not recorded. Leave the field empty when nothing is known; never write `none` for "unknown". Exception: beer, radlers, ciders and beer-based mixes get `co2` by type — their CO₂ comes from fermentation and is usually not listed on the label.
- `canManufacturer` — list, because different batches/markets may use different can makers. AG and AMP are the same company (Ardagh Metal Packaging) → use `amp`. Only for cans; leave empty when the maker is not marked on the can.
- `listexUrls` — links to the same product on listex.info, including other packaging and volumes (e.g. a 0.5 l can review may also link the 1.5 l PET bottle). Do not link a different line of the same brand (e.g. regular vs premium water) or a different recipe (e.g. with/without sweeteners).

For friendly and subscriber reviews, the minimum required fields are: `aliases`, `author`, and `types` (`types` may come from the linked product). Other fields are optional unless needed for a specific review.

## 🥫 Products (shared drink data)

When a drink has two or more reviews, its label data lives once in a **product** note instead of being copied into every review (design: `docs/products.md`).

- **Where**: `content/products/[brand]/[slug].md`, frontmatter only (template `templates/продукт.md`). The file name is a lowercase slug (`monster-juiced-viking-berry`) so it never clashes with review names; the human name goes into `aliases`.
- **What a product is**: one market version / recipe of a drink (one label). Other volumes of the same recipe are the same product (list them all in `volume` and `listexUrls`). A different recipe (zero vs sugar) is a separate product. The same drink sold in another market with a slightly different label (US 0.473 l, 33 mg vs UA 0.5 l, 32 mg) stays **one** product: the product holds the version most reviews are about (usually the Ukrainian one), and the review of the other version overrides the fields that differ (see Linking).
- **Product fields**: `brand`, `types`, `taste`, `manufacturer`, `container`, `volume`, `caffeine`, `kcal`, `carbs`, `sugars`, `alco`, `sweeteners`, `gas`, `canManufacturer`, `primaryColors`, `availability`, `listexUrls`, `externalUrl` (brand/product page, not inherited by reviews). Same rules as the review fields above.
- **Linking**: a review sets `product: "[[slug]]"`. Every product field the review leaves empty is taken from the product; a non-empty review field overrides it (lists are replaced whole). Override only when the reviewed can really differs (another market version, another batch, another can maker). A review of another market version must fill **every** label field of its own can (`volume`, `caffeine`, `kcal`, `carbs`, `sugars`, `sweeteners`, `canManufacturer`, …): any field left empty is taken from the product, i.e. from the other version. Example: `own/Monster juiced viking berry.md` (US can) links `[[monster-juiced-viking-berry]]` (UA can) and keeps its own US values. Review-only fields stay in the review: `aliases`, `author`, `status`, dates, `summary`, `cover`, `gallery`, `externalUrl` (Telegram post), `contentTgPosts`, `sponsor`, `favorite`, `related`.
- **When**: create a product when a drink gets its second review. Single reviews may keep their data inline.
- **Source of truth**: the product is filled from the label / listex by the editor, not from whichever review came first. Own reviews of a product currently keep their inline fields too.
- **Lint**: `python -I .github/scripts/products_lint.py` lists groups of reviews of one drink whose facts differ, broken `product` links, overrides (review values that differ from the product, with a ⚠ when a review overriding `volume` or several label fields still inherits other label fields from the product; a single overridden field such as caffeine 30 vs 32 is a batch difference and is fine) and review fields that just repeat the product (`--strip` removes those). It also runs as the non-blocking `products-lint` job of the publish workflow (report in the run summary). The site build fails on a `product` link that does not resolve and on an unknown key in a product (the products schema is strict).

## 🔍 Editorial Checklist

Before approving a review:
- [ ] All mandatory sections present
- [ ] Specifications match official sources (packaging, manufacturer website); for a review linked to a product, check the facts in the product note
- [ ] A drink with ≥2 reviews has a product, and every review of it links to the product
- [ ] Flavor name matches official branding
- [ ] Availability rating justified with reasoning
- [ ] At least one related review linked
- [ ] Images organized in correct asset folder
- [ ] No typos or formatting inconsistencies
- [ ] Tone appropriate (honest, informative, not overly opinionated)
- [ ] No misleading claims (verify caffeine, calories, ingredients)

## 👥 Reviewer Categories

- **Own** — Primary reviewer(s)' personal reviews
- **Friendly** — Invited/trusted contributors
- **Subscribers** — Community submissions

All categories follow the same quality standards. Subscriber reviews may need additional fact-checking.

## 🔀 Git Commits

- Use [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): summary` — e.g. `ci: move publish cron off the top of the hour`, `feat(reviews): add kcal, carbs and sugars fields`.
- Write commit messages in English.
- No `Co-Authored-By` trailers or other AI attribution lines.
