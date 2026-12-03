# Продукти: спільні дані для кількох оглядів одного напою

> **Статус:** пропозиція, ще не реалізовано
> **Дата:** 2026-12-03
> **Зачіпає:** `content/` (нова папка `products/`, frontmatter оглядів), гілку `site` (схема Astro, групування, статистика), `templates/`, `bases/`, `AGENTS.md`, `.github/workflows/publish.yml`

## 1. Проблема

На один напій часто буває кілька оглядів: власний, дружні, від підписників. Кожен огляд зараз сам зберігає всі дані про напій у frontmatter: кофеїн, об'єм, КБЖВ, підсолоджувачі, газ, виробника банки, посилання на listex. Через це:

- **Дані копіюються вручну** і з часом розходяться. Виправлення в одному огляді не потрапляє в інші.
- **Дружні огляди й огляди підписників неповні.** Власний огляд має ~13–14 заповнених «продуктових» полів, дружній — 3–6. Тобто на сторінці дружнього огляду немає ні КБЖВ, ні підсолоджувачів, хоча вони вже відомі з власного огляду.
- **Статистика рахує напій кілька разів.** `/stats` будує розподіли кофеїну/ккал по оглядах, тому напій із трьома оглядами має втричі більшу вагу.

### Масштаб (станом на 2026-12-03)

| Показник | Значення |
|---|---|
| Оглядів усього | 525 |
| Напоїв із ≥2 оглядами (за назвою файлу) | **76** |
| Оглядів у цих групах | 177 (≈ третина бази) |
| Розмір груп | 52 × 2 огляди, 23 × 3, 1 × 4 |
| Груп, де ТТХ уже розходяться | 16 (ще кілька — лише за `taste`; повний список — у [додатку](#додаток-усі-групи)) |

Плюс 4 пари з **різними назвами файлів, але однаковим listex-посиланням**. Сайт їх не групує, бо групування йде за назвою/aliases (див. [§ 6](#6-кандидати-для-пілоту)).

## 2. Що вже є

- **Сайт уже групує огляди за напоєм**: `src/utils/groupReviewsByDrink.ts` у гілці `site` об'єднує огляди зі спільним alias або назвою файлу (union-find) і будує сторінку `/drinks`. Проте групує він лише заголовки й обкладинки. ТТХ кожен огляд показує свої.
- **Шаблони** `огляд (дружній).md` і `огляд (від підписників).md` уже мінімальні (`aliases`, `author`, `types`, `volume`, `taste`…). Дані про продукт туди ніхто не переносить, і це правильно, якщо дані житимуть деінде.

Нова фіча не замінює групування, а дає йому джерело даних.

## 3. Ключове рішення: що таке «продукт»

**Продукт = конкретна ринкова версія напою (SKU), а не «смак бренду».** Ось чому:

| Напій | Власний огляд | Дружні/підписники | Причина |
|---|---|---|---|
| Monster juiced viking berry | 0.473 л, 33 мг | 0.5 л, 32 мг | US-банка проти української |
| Monster nitro cosmic peach | 0.473 л, 33 мг | 0.5 л, 32 мг | те саме |

Якщо звести такі огляди до одного «продукту», то на одну з версій потраплять чужі цифри. Тому:

- один продукт — один набір даних з етикетки однієї версії (ринок, рецептура);
- різні **об'єми однієї рецептури** (0.25 / 0.5 банка, 1.5 л PET) — це **той самий продукт**. Так уже написано в `AGENTS.md` для `listexUrls`: «including other packaging and volumes»;
- **інша рецептура** (zero / з цукром, інший ринок з іншим складом) — це **інший продукт**.

Природний ідентифікатор продукту — EAN/listex-посилання. Але воно є не завжди (імпорт, US-банки), тому ключем лишається назва файлу продукту.

## 4. Розподіл полів

| Де живе | Поля |
|---|---|
| **Продукт** (з етикетки, однакове для всіх оглядів) | `brand`, `types`, `manufacturer`, `container`, `volume`, `caffeine`, `kcal`, `carbs`, `sugars`, `sweeteners`, `gas`, `canManufacturer`, `alco`, `listexUrls`, `primaryColors`, `availability`, `externalUrl` бренду (якщо є) |
| **Огляд** (про конкретний текст і людину) | `aliases`, `author`, `status`, `createdAt`, `publishedAt`, `updatedAt`, `summary`, `cover`, `gallery`, `externalUrl` (пост у ТГ), `contentTgPosts`, `sponsor`, `favorite`, `related`, `pinned`, `hidden` |
| **Під питанням** | `taste` — див. [відкриті питання](#8-відкриті-питання) |

Правило злиття: **поле огляду перекриває поле продукту**. Порожнє поле в огляді означає «взяти з продукту». Списки замінюються цілком, а не зливаються. Override потрібен рідко: коли конкретна банка відрізнялась від продукту (інша партія, інший `canManufacturer`).

## 5. Варіанти реалізації

### A. Нотатки продуктів + посилання з оглядів ⭐ рекомендовано

Окрема папка `content/products/`, у кожній нотатці лише frontmatter продукту. Огляд посилається на неї полем `product`.

```
content/products/
  monster/
    monster-juiced-viking-berry.md      ← UA, 0.5
    monster-juiced-viking-berry-us.md   ← US, 0.473
  nonstop/
    nonstop-stalker-violet.md
```

```yaml
# content/products/monster/monster-juiced-viking-berry-us.md
---
aliases:
  - Monster juiced viking berry (US)
brand: monster/juiced
types: [energy]
manufacturer: monster energy limited
container: [can]
volume: ["0.473"]
caffeine: 33
kcal: 42
carbs: 11
sugars: 10.3
sweeteners: [sugar, glucose, sucralose, juice/apple, juice/cherry, juice/blackberry, juice/bilberry, maltodextrin]
gas: [co2]
canManufacturer: [canpack]
primaryColors: [pink, blue, white]
availability: 3
---
```

```yaml
# content/reviews/subscribers/makmed1337/Monster juiced viking berry.md
---
product: "[[monster-juiced-viking-berry]]"
author: makmed1337
aliases:
  - Monster juiced viking berry
status: published
externalUrl: https://t.me/kallection/34751
publishedAt: 2026-02-21
cover: "[[photo_2026-02-21_21-28-57.jpg]]"
---
```

**Чому slug-назви для файлів продуктів:** Obsidian резолвить `[[Monster juiced viking berry]]` за назвою файлу. Якщо продукт називатиметься так само, як огляди, посилання стане неоднозначним. Slug (`monster-juiced-viking-berry`) не перетинається з назвами оглядів, а людська назва йде в `aliases`.

**Зміни на сайті (гілка `site`):**

1. `src/content.config.ts`: нова колекція `products` (glob по `src/data/products`) зі схемою, яка повторює «продуктову» частину схеми `reviews`. Перевірка `sugars ≤ carbs` переїжджає туди.
2. У схемі `reviews` з'являється поле `product: z.string().nullish()`. Вікі-посилання `"[[slug]]"` або `"[[slug|текст]]"` нормалізується в id. Окремо перевіряємо, що такий продукт існує: краще впасти на білді, ніж тихо показати порожні ТТХ.
3. Новий хелпер `getReviewFacts(review)` → `{ ...product.data, ...nonEmpty(review.data) }`. Його використовують `ReviewDetails.astro`, `stats.astro`, OG-картинки — усюди, де зараз читають `review.data.caffeine` тощо.
4. `groupReviewsByDrink.ts`: `product` стає першим (найсильнішим) ключем групування, перед aliases/назвою файлу. Тоді `Jett green` і `Jett kivi-apple` нарешті об'єднаються. Окремі US/UA-продукти лишаються в одній групі `/drinks`, якщо мають спільний alias, але з різними ТТХ.
5. `/stats`: розподіли за ТТХ (кофеїн, ккал, газ, банка, підсолоджувачі) рахуються **по продуктах**, а не по оглядах. Лічильники оглядів/авторів лишаються по оглядах.
6. `.github/workflows/publish.yml` (у `main`): у кроці «Sync content into site» додати `cp -r vault/content/products site/src/data/products`.

**Зміни у сховищі (Obsidian):**

- Bases: нові view по продуктах. У view оглядів значення тягнуться з пов'язаної нотатки формулою на кшталт `product.asFile().properties.caffeine` (точний синтаксис перевірити на поточній версії Bases).
- Шаблон `продукт.md`; у шаблонах оглядів додати поле `product:`.
- `AGENTS.md`: розділ про продукти, оновлений Editorial Checklist (ТТХ звіряються в продукті, а не в кожному огляді).

| ✅ Плюси | ❌ Мінуси |
|---|---|
| Одне джерело правди для ТТХ | Треба міняти код сайту і workflow |
| Дружні огляди й огляди підписників автоматично отримують повні ТТХ | Ще одна сутність для підтримки |
| Чесна статистика по напоях | Bases показуватимуть успадковані поля лише через формули |
| Сумісно з наявними оглядами: без `product` усе працює як зараз | |

### B. Дворівнева модель: «напій» + «версії»

Як A, але ще з батьківською сутністю «напій» (`monster-juiced-viking-berry`), до якої прив'язані версії (`…-ua`, `…-us`). Батько тримає спільне (бренд, смак, кольори), версії — етикетку.

Модель найточніша, але для нинішніх даних надлишкова: ринкові розбіжності поки є лише в 2–3 групах. **Можна дійти до неї пізніше**, додавши продуктам поле `parent`, без переробки оглядів.

### C. Лишити дублювання + скрипт перевірки (lint)

Скрипт групує огляди (за назвою, aliases, `listexUrls`) і виводить поля, що розходяться. Його можна запускати вручну або в CI.

Майже нульова вартість, і він одразу знаходить помилки (див. [§ 6](#6-кандидати-для-пілоту)). Але копіювання нікуди не зникає, а неповні дружні огляди такими й лишаються.

**Варто зробити в будь-якому разі** як фазу 0: цей скрипт стане і інструментом міграції, і перевіркою «override в огляді дорівнює значенню продукту → прибрати зайве».

### D. Шаблон Templater, що копіює дані з наявного огляду

Пришвидшує створення нового огляду, але це те саме копіювання, тільки автоматичне: виправлення не поширюються, розбіжності накопичуються. **Не рекомендується.**

### Порівняння

| | A. Продукти | B. Напій + версії | C. Lint | D. Templater |
|---|---|---|---|---|
| Прибирає дублювання | ✅ | ✅ | ❌ | ❌ |
| Повні ТТХ у чужих оглядах | ✅ | ✅ | ❌ | частково |
| Різні ринки/версії | ✅ (окремі продукти) | ✅✅ | — | ❌ |
| Зміни на сайті | середні | великі | немає | немає |
| Зусилля на міграцію | поступово | великі | немає | немає |

## 6. Кандидати для пілоту

### 6.1. Групи з розбіжностями (міграція одразу виправляє дані)

| Напій | Оглядів | Що розходиться | Що робити |
|---|---|---|---|
| **Monster juiced viking berry** | 4 | `volume` 0.473 / 0.5, `caffeine` 33 / 32, `brand` `monster` / `monster/juiced` | 2 продукти: US (own) і UA (3 інші). У decepti_on виправити `brand` на `monster/juiced` |
| **Monster nitro cosmic peach** | 3 | `volume` 0.473 / 0.5, `caffeine` 33 / 32 | 2 продукти: US і UA. Перевірити `gas` для UA-банки (`co2` + `n2o` за `AGENTS.md`) |
| **Nonstop stalker violet** | 3 | `taste`: у Sanb_s `mango, orange`, в інших `mango, pear`; `volume` | Схоже на помилку в огляді Sanb_s. Продукт один (listex однаковий у всіх трьох) |
| **Воля жовта** | 2 | `volume` 0.25 (decepti_on) / 0.33 (own) | listex у обох веде на 0.33 → помилка в дружньому огляді |
| **Monster ultra paradise** | 3 | `caffeine` 30 (own) / 32 (Sanb_s) | Звірити з етикеткою. Власний огляд має повний набір з етикетки, тому найімовірніше правильне 30 |
| **Monster ultra peachy keen** | 3 | `caffeine` 30 / 32 | те саме |
| **Monster ultra violet** | 3 | `caffeine` 30 / 32 | те саме |
| **Своя лінія recharge wild dog cactus** | 2 | `caffeine` 30 / 32, `taste` | те саме |
| **Nonstop stalker green / orange / red, Nonstop zoom** | 2–3 | `volume`: у частині оглядів `[0.25]`, в інших `[0.5, 0.25]` | Один продукт, `volume: ["0.5", "0.25"]` |
| **Battery unicorn, Pulls заряд помсти, Mojo chinotto, Mojo mint-lime** | 2 | `volume` і `listexUrls`: у дружньому огляді лише один об'єм | Один продукт з усіма об'ємами |

### 6.2. Різні назви, але однаковий listex (сайт їх зараз не групує)

| Огляди | Що з цим |
|---|---|
| `Jett kivi-apple` (own) і `Jett green` (decepti_on) | Один напій → один продукт. Після міграції об'єднаються на `/drinks` |
| `Jett mango-orange` (own) і `Jett orange` (decepti_on) | те саме |
| `Redbull peach edition` (own) і `Redbull peach edition zero` (decepti_on) | **Різні рецептури** → різні продукти. listex у zero-огляді, ймовірно, хибний (за `AGENTS.md` не можна лінкувати іншу рецептуру) |
| `Redbull winter edition` (own) і `Redbull glacier edition` (decepti_on) | Перевірити: це перейменування того самого напою чи помилкове посилання (listex веде на «зі смаком малини», а у власному огляді смак `apple/fuji, ginger`) |

### 6.3. «Чисті» групи для перевірки механіки

Без розбіжностей: на них зручно перевірити, що сайт рендерить усе так само, як до міграції, і що дружні огляди отримали повні ТТХ.

- **Battery juiced peach lemonade** (own, decepti_on, Sanb_s)
- **Monster juiced rio punch** (own, decepti_on, Super_skrull)
- **Nonstop spark** (own, decepti_on, Super_skrull)
- **NS bubblegum** (own + 2 огляди підписників: cvrslxrd, dggdyh). Перевіряє сценарій саме для підписників
- **Monster ultra golden pineapple** (decepti_on, Sanb_s, Super_skrull). Єдина велика група **без власного огляду**: продукт доведеться заповнити з нуля, тож це перевірка сценарію «продукт без own»

## 7. План міграції

| Фаза | Що | Результат |
|---|---|---|
| **0. Lint** | Скрипт звіту про групи й розбіжності (варіант C) | Список того, що виправити; інструмент для наступних фаз |
| **1. Підтримка на сайті** | Колекція `products`, поле `product`, `getReviewFacts`, групування, статистика, крок у workflow | Нічого не змінюється, поки немає жодного продукту (зворотна сумісність) |
| **2. Пілот** | 5–10 груп із § 6 | Перевірка рендеру, Bases, шаблонів на реальних даних |
| **3. Масова міграція** | Решта 76 груп; скрипт створює продукт з власного огляду (найповнішого), а з оглядів прибирає поля, що збігаються | Дублювання зникає |
| **4. Правила** | Шаблони, Bases, `AGENTS.md`, чекліст | Нові огляди одразу пишуться з `product` |

Продукт створюється **лише тоді, коли з'являється другий огляд**. Одиночні огляди (~350) можна не чіпати: без `product` вони працюють як зараз. Окреме рішення — чи переводити згодом усі огляди на продукти заради однорідності.

## 8. Відкриті питання

1. **`taste`: офіційний смак чи враження?** Зараз поле змішує обидва: для Monster nitro cosmic peach Sanb_s і Super_skrull пишуть `peach, can`, own — `peach, sugar`; Sanb_s до кактуса додає `plastic`; own до Hell peach-lemon — `tutti-frutti`. Варіанти:
   - `taste` (офіційний, з пакування) → у продукт; суб'єктивні теги → нове поле огляду (напр. `notes` / `perceivedTaste`);
   - або `taste` лишається в огляді, як зараз.
2. **`availability`** — властивість продукту, але оцінка суб'єктивна і змінюється з часом (вже є `availability_new`). Лишити в продукті одне значення від основного автора?
3. **`favorite`** — точно поле огляду (хто саме любить). Чи потрібне агреговане «улюблене» на рівні продукту?
4. **Сторінка продукту на сайті** — чи потрібна окрема сторінка (`/drinks/<product>`) з ТТХ і списком оглядів, чи достатньо нинішньої групи на `/drinks` + ТТХ у кожному огляді?
5. **Кого вважати джерелом правди, коли власного огляду немає** (як для Monster ultra golden pineapple)? Пропозиція: продукт заповнює редактор з етикетки/listex, а не автор огляду.

## Додаток: усі групи

Групування за назвою файлу (без урахування регістру), стан на 2026-12-03. «Розбіжності» — лише поля `volume`, `caffeine`, `kcal`, `carbs`, `sugars`, `listexUrls`, `brand` серед оглядів, де поле заповнене. Порожні поля в дружніх оглядах не рахуються.

| Напій | Оглядів | Автори | Розбіжності в ТТХ |
|---|---|---|---|
| Monster juiced viking berry | 4 | own, decepti_on, makmed1337, ritual_huitual | `volume`, `caffeine`, `brand` |
| Battery juiced peach lemonade | 3 | own, decepti_on, Sanb_s | — |
| Battery juiced sour apple | 3 | own, decepti_on, Sanb_s | — |
| Burn white gummy bear | 3 | own, decepti_on, Super_skrull | — |
| Hell peach-lemon | 3 | own, decepti_on, Super_skrull | — |
| Monster juiced bad apple | 3 | own, decepti_on, Sanb_s | — |
| Monster juiced khaotic | 3 | own, decepti_on, Sanb_s | — |
| Monster juiced pipeline punch | 3 | own, decepti_on, Super_skrull | — |
| Monster juiced rio punch | 3 | own, decepti_on, Super_skrull | — |
| Monster lando norris | 3 | own, decepti_on, Sanb_s | — |
| Monster nitro cosmic peach | 3 | own, Sanb_s, Super_skrull | `volume`, `caffeine` |
| Monster ultra black | 3 | own, decepti_on, Super_skrull | — |
| Monster ultra fantasy ruby red | 3 | own, decepti_on, Super_skrull | — |
| Monster ultra golden pineapple | 3 | decepti_on, Sanb_s, Super_skrull | — |
| Monster ultra paradise | 3 | own, decepti_on, Sanb_s | `caffeine` |
| Monster ultra peachy keen | 3 | own, Sanb_s, Super_skrull | `caffeine` |
| Monster ultra violet | 3 | own, decepti_on, Super_skrull | `caffeine` |
| Nonstop 20 years edition | 3 | own, decepti_on, Super_skrull | — |
| Nonstop juice series splash | 3 | own, decepti_on, Super_skrull | — |
| Nonstop spark | 3 | own, decepti_on, Super_skrull | — |
| Nonstop stalker green | 3 | own, decepti_on, Sanb_s | `volume` |
| Nonstop stalker violet | 3 | own, decepti_on, Sanb_s | `volume` |
| NS bubblegum | 3 | own, cvrslxrd, dggdyh | — |
| Квас тарас flower power | 3 | own, decepti_on, Sanb_s | — |
| Battery electric | 2 | own, decepti_on | — |
| Battery exotic | 2 | own, decepti_on | — |
| Battery frsh | 2 | own, decepti_on | — |
| Battery unicorn | 2 | own, Super_skrull | `volume` |
| Borjomi energia citrus mix | 2 | own, ritual_huitual | — |
| Bronx zero | 2 | own, decepti_on | — |
| Bronx zero coffee | 2 | own, decepti_on | — |
| Burn fruit punch | 2 | own, decepti_on | — |
| Burn guava | 2 | own, decepti_on | — |
| Burn orange fire | 2 | own, decepti_on | — |
| Cheat code charge | 2 | own, Sanb_s | — |
| Cheat code ultra | 2 | own, Sanb_s | — |
| Cult juicy ocean | 2 | own, Sanb_s | — |
| Cult watermelon dreams | 2 | own, Sanb_s | — |
| Hell carnival cotton candy | 2 | own, decepti_on | — |
| Hell goji berry | 2 | own, decepti_on | — |
| Hell ice coffee strawberry latte | 2 | own, decepti_on | — |
| Hell sparkler | 2 | own, decepti_on | — |
| Hell Spritz Lime | 2 | own, decepti_on | — |
| Hell Spritz Maracuja | 2 | own, decepti_on | — |
| Hell strawberry-banana | 2 | own, decepti_on | — |
| Hell Summer Chillin’ Guanabana | 2 | own, decepti_on | — |
| Komodo banana | 2 | own, Super_skrull | — |
| Komodo cactus | 2 | own, Sanb_s | — |
| Mojo chinotto | 2 | own, decepti_on | `volume`, `listexUrls` |
| Mojo mint-lime | 2 | own, decepti_on | `volume`, `listexUrls` |
| Monster black zero | 2 | own, Sanb_s | — |
| Monster juiced aussie style lemonade | 2 | own, decepti_on | — |
| Monster juiced mango loco | 2 | own, decepti_on | — |
| Monster juiced monarch | 2 | own, Sanb_s | — |
| Monster juiced pacific punch | 2 | own, Super_skrull | — |
| Monster lewis hamilton | 2 | own, Super_skrull | — |
| Monster ultra strawberry dreams | 2 | own, decepti_on | — |
| Monster ultra white | 2 | own, Sanb_s | — |
| Nonstop military | 2 | own, decepti_on | — |
| Nonstop stalker orange | 2 | own, decepti_on | `volume` |
| Nonstop stalker red | 2 | own, decepti_on | `volume` |
| Nonstop zoom | 2 | own, decepti_on | `volume` |
| NS original | 2 | own, dggdyh | — |
| Pitbull coffee | 2 | own, decepti_on | — |
| Pulls заряд помсти | 2 | own, Sanb_s | `volume` |
| Redbull green edition | 2 | own, decepti_on | — |
| Redbull red edition | 2 | own, Sanb_s | — |
| Revo energy grape | 2 | own, decepti_on | — |
| Revo energy original | 2 | own, decepti_on | — |
| Tiger classic max | 2 | own, Sanb_s | — |
| Воля жовта | 2 | own, decepti_on | `volume` |
| Воля кава-апельсин | 2 | own, decepti_on | — |
| Воля синя | 2 | own, decepti_on | — |
| Живчик моно валеріана | 2 | own, decepti_on | — |
| Живчик моно лаванда | 2 | own, decepti_on | — |
| Своя лінія recharge wild dog cactus | 2 | own, Sanb_s | `caffeine` |
