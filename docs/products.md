# Продукти: спільні дані для кількох оглядів одного напою

> **Статус:** реалізовано варіант A: фази 0–3, частково 4 (див. [§ 7.1](#71-що-реалізовано-2026-12-17--2026-12-18))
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

## 7.1. Що реалізовано (2026-12-17 — 2026-12-18)

### Фаза 0 — lint

`.github/scripts/products_lint.py` (потрібен PyYAML):

```
python -I .github/scripts/products_lint.py            # групи з розбіжностями, перекриття, биті посилання
python -I .github/scripts/products_lint.py --all      # усі групи
python -I .github/scripts/products_lint.py --strip    # прибрати з оглядів поля, що повторюють продукт
```

- Групує огляди за назвою файлу, aliases, listex-посиланнями (з `/uk/` і без) та `product`. Значення порівнюються **після** підстановки з продукту, тобто так само, як на сайті.
- **Groups** — справжні розбіжності: хоча б один огляд групи не прив'язаний до продукту або самі продукти групи мають різні значення.
- **Overrides** — огляди, прив'язані до продукту, які задають своє значення, у форматі «значення огляду (значення продукту)». Позначка ⚠ з'являється, якщо огляд перекриває `volume` або два й більше полів з етикетки (тобто описує іншу версію напою), але решту полів етикетки ще успадковує з продукту. Одне перекрите поле, як-от кофеїн 30 / 32, вважається різницею між партіями і ⚠ не дає.
- **Redundant overrides** — поля огляду, що дослівно повторюють продукт. Зараз це лише власні огляди, які навмисно зберегли свої поля.
- Код виходу 1, якщо є биті посилання на продукт, дублікати id або в продукті є невідомий ключ (та сама перевірка, що й у суворій схемі на сайті).
- **У CI:** окремий job `products-lint` у `.github/workflows/publish.yml` запускає lint при кожному publish і кладе звіт на сторінку summary запуску. Деплой від нього не залежить: помилка lint робить запуск червоним, але сайт публікується (битий `product` і так зупиняє білд сайту).

### Фаза 1 — сайт (гілка `site`)

Від плану в § 5.A є одне відхилення: замість хелпера `getReviewFacts()` злиття відбувається **в лоадері `reviews`**, до валідації схемою (`src/utils/products.ts` + обгортка `parseData` у `src/content.config.ts`). Тому `review.data` вже злитий для всіх споживачів: сторінки огляду, фільтрів `/reviews`, статистики, OG-картинок і їхніх `cacheKey`. Правити кожне місце, де читається `review.data.caffeine`, не довелося.

- **Правило злиття.** Порожнє поле огляду (YAML `null`, відсутнє або порожній рядок) береться з продукту, заповнене має пріоритет. Списки замінюються цілком, `[]` вважається значенням. `externalUrl` не успадковується: в огляді це пост у ТГ, а в продукті — сторінка бренду.
- **Id продукту** = назва файлу в нижньому регістрі; посилання `[[slug]]`, `[[slug|текст]]`, `[[папка/slug.md]]` і просто `slug` нормалізуються в цей id. Дублікат id або неіснуючий продукт валить `astro sync`/`build` з назвою файлу.
- **Колекція `products`** перевіряє продукти тією самою схемою фактів, що й огляди, включно з `sugars ≤ carbs`. Схема **сувора**: невідомий ключ (типово одрук на кшталт `caffein: 32`) валить білд, інакше факт мовчки лишився б порожнім у всіх прив'язаних оглядах. Огляди лишаються нестрогими, бо мають `tags`, `availability_new` та інші поля лише для сховища. Лоадер оглядів читає файли продуктів напряму (`readProducts()`), бо працює до того, як content layer готовий.
- **`/drinks`**: `product:<id>` став додатковим ключем групування, тож огляди з різними назвами одного продукту (Jett kivi-apple / Jett green, Jett mango-orange / Jett orange) тепер в одній картці.
- **`/stats`**: розподіли за ТТХ (тара, підсолоджувачі, кофеїн, алкоголь, газ, виробник банки, ккал, цукри, кількість без цукру) рахуються по продуктах (`uniqueByProduct`): огляди одного продукту дають один запис, огляди без `product` — по запису кожен. Лічильники оглядів, авторів, брендів, смаків і часові графіки — як і раніше, по оглядах.
- **Деплой.** Workflow (`main`) і `Dockerfile` (`site`) копіюють `content/products`, якщо папка є; `src/data/products/.gitkeep` у `site`. Документація — `agents.md` у гілці `site`.

### Фаза 2 — пілот

Продукти `monster-juiced-viking-berry`, `monster-ultra-golden-pineapple` (без власного огляду), `nonstop-spark`, `ns-bubblegum`. У decepti_on Viking berry прибрано хибне `brand: monster`: тепер він успадковує `monster/juiced`.

**Зміна рішення з § 3:** ринкові версії з дещо іншою етикеткою (US 0.473 л / 33 мг проти UA 0.5 л / 32 мг) не розносимо по окремих продуктах. Продукт один і описує версію, про яку більшість оглядів (UA), а огляд іншої версії перекриває поля, що відрізняються. Такий огляд має заповнити **всі** поля зі своєї етикетки, бо порожні візьмуться з продукту (lint ловить це позначкою ⚠). Окремим продуктом лишається лише інша рецептура (zero / з цукром).

### Фаза 3 — масова міграція (2026-12-18)

Одноразовим скриптом мігровано решту груп. Пілот разом із фазою 3 дав такий результат:

| Показник | Значення |
|---|---|
| Продуктів | **80** (4 пілотні + 76 нових) |
| Оглядів з `product` | 183 |
| Груп з ≥2 оглядами, повністю прив'язаних | 78 з 79 (неприв'язана лише Redbull winter / glacier, див. нижче) |
| Розбіжностей за lint | 0 |
| Полів прибрано з дружніх оглядів і оглядів підписників | 706 |

Як будувався продукт:

- Джерелом був **власний огляд**. Якщо поле у власному огляді порожнє, а всі інші огляди групи, де воно заповнене, дають одне значення, бралося воно: здебільшого це `listexUrls` з дружніх оглядів.
- Продукти лежать у `content/products/<бренд>/<slug>.md`; бренд — частина `brand` до `/`, slug — назва файлу власного огляду в нижньому регістрі з дефісами. Кириличні назви лишаються кириличними (`воля/воля-жовта.md`).
- Власні огляди отримали `product`, але свої поля зберегли, щоб не зламати Bases і робочий процес. Їх можна почистити через `--strip`, коли буде впевненість у продуктах.
- З дружніх оглядів і оглядів підписників прибрано поля, що збігаються з продуктом.

Рішення щодо груп з розбіжностями:

| Випадок | Групи | Рішення |
|---|---|---|
| Дружній огляд — підмножина продукту (`volume`, `listexUrls`, `container`) | Nonstop stalker green / orange / red / violet, Nonstop zoom, Pulls заряд помсти, Mojo chinotto, Mojo mint-lime, Battery unicorn, Квас тарас flower power (`can` ⊂ `can, plastic`) | Продукт з усіма об'ємами й посиланнями; поле з дружнього огляду прибрано |
| Помилковий об'єм | Воля жовта (0.25 у decepti_on) | Помилка: listex обох оглядів веде на 0.33. Прибрано, огляд успадковує 0.33 |
| `taste` | Hell peach-lemon, Hell Spritz Maracuja, Monster black zero, Nonstop military, Квас тарас flower power, Battery unicorn, Своя лінія recharge wild dog cactus | Правильним вважаємо власний огляд; смаки в дружніх оглядах прибрано. Для Battery unicorn перевірено на listex: склад — «ароматизатор "Цукрова вата"», тож `original` у Super_skrull хибний |
| `taste`, помилка | Nonstop stalker violet | У Sanb_s `mango, orange` → прибрано, правильно `mango, pear` |
| Інша рецептура | Redbull peach edition / peach edition zero | Два продукти. listex у zero-огляді вів на версію з цукром (за listex: склад «Вода, цукроза, глюкоза», 11 г цукру), тож посилання прибрано і в zero-продукту listex порожній |
| Ринкова версія | Monster nitro cosmic peach | Один продукт (UA: 0.5 л, 32 мг, з дружніх оглядів); власний огляд (US: 0.473 л, 33 мг) перекриває свої поля |
| `caffeine` 30 / 32 | Monster ultra paradise, peachy keen, violet, Jett mango-orange / Jett orange, Своя лінія recharge wild dog cactus | Буває по-різному між партіями: продукт — 30 (власний огляд), у дружніх оглядах лишається перекриття 32 |
| Явна помилка в типі | Mojo mint-lime (decepti_on: `energy`) | Прибрано, огляд успадковує `fizzy` |

Залишені перекриття (видно в розділі Overrides у lint): кофеїн 32 у п'яти дружніх оглядах, US-банки у двох власних оглядах (Viking berry, nitro cosmic peach) і `primaryColors` у ritual_huitual Borjomi energia citrus mix (кольори суб'єктивні, лишено як є).

### Фаза 4 (частково)

- Поле `product:` у всіх шаблонах оглядів, новий шаблон `templates/продукт.md`.
- `bases/products.base`: продукти, продукти без даних з етикетки, огляди з ефективними значеннями.
- **Bases і успадковані поля.** Obsidian про злиття не знає, тож у мігрованих оглядах `types`, `caffeine` тощо для Bases порожні. Через це огляди випадали з views за типом, а перевірки в issues-базах мовчки переставали працювати. Тому в базах, що показують дружні огляди й огляди підписників, з'явились формули `eff_<поле>: if(<поле>.isEmpty(), product.asFile().properties.<поле>, <поле>)`, і фільтри та колонки перейшли на них:
  - `all by type.base` — усі views за типом (`formula.eff_types`);
  - `all custom.base` — view «friendly»;
  - `friendly issues.base`, `subscribers issues.base` — перевірки `energy` без кофеїну й `alco` без алкоголю;
  - `all by status.base` — колонки `types` і `volume`.

  Views «types is empty» в issues-базах лишились на сирому полі з умовою `product.isEmpty()`, бо їм формула не потрібна. Бази лише з власними оглядами (`own *`) не змінені: власні огляди зберегли свої поля. **Перевірено через Obsidian CLI** (`obsidian base:query`, 2026-12-18): Bases сприймає текстове `product: "[[slug]]"` як посилання, тож `product.asFile().properties.*` працює.
  - `products.base` → «reviews with product»: 183 з 183 прив'язаних оглядів, у всіх є `eff_volume`.
  - `all by type.base`: 99 мігрованих не власних оглядів повернулися у view «energy», Mojo і Живчик — у «fizzy».
  - `all custom.base` → «friendly»: порожній.
  - `all by status.base` → «Published»: `eff_types` заповнений у всіх 105 мігрованих оглядах.
  - `friendly issues.base` → «published, but not full»: усі 101 рядок пояснюються реальними причинами (75 — порожній `cover`, як і до міграції; решта — енергетик без кофеїну, зокрема три огляди Monster ultra golden pineapple, у продукті якого кофеїну немає).
- Розділ «Products» і пункти чекліста в `AGENTS.md`.

## 7.2. Виявлені особливості

### Дані

- **Власний огляд — найкраще джерело ТТХ.** Майже всі розбіжності були в дружніх оглядах: неповні об'єми, один об'єм замість кількох, смакові теги, помилковий об'єм (Воля жовта), помилковий тип (Mojo mint-lime), хибний listex (Redbull peach edition zero).
- **listex надійно групує огляди з різними назвами** (Jett kivi-apple / green, mango-orange / orange), але може й хибно склеїти різні напої, коли посилання помилкове (Redbull peach edition / zero).
- **Redbull winter edition / Redbull glacier edition** не мігровано: спільне listex веде на «зі смаком малини», а у власному огляді смак `apple/fuji, ginger`. Треба вирішити, це перейменування одного напою чи хибне посилання.
- **Ринкову версію за даними не видно.** «Група без розбіжностей» означає лише, що заповнені поля не суперечать одне одному. Якщо власний огляд написаний про US-банку, а дружній не вказав об'єм і кофеїн, продукт з власного огляду може не збігатися з тим, що пив автор дружнього огляду.
- **UA-продукти ринкових версій неповні.** У `monster-juiced-viking-berry` і `monster-nitro-cosmic-peach` порожні КБЖВ, підсолоджувачі, газ і банка: етикетку UA-банки ніхто не переписував. Для nitro варто перевірити газ (`co2` + `n2o` за `AGENTS.md`).
- **Кофеїн 30 / 32 у Monster ultra та подібних** — реальна різниця між партіями, а не помилка, тому лишається перекриттям в огляді.

### Сайт

- **Дружні огляди й огляди підписників тепер показують повні ТТХ.** Зі 105 прив'язаних не власних оглядів 96 мають КБЖВ, підсолоджувачі й газ, яких раніше не мали. Перевірено на зібраних сторінках (Super_skrull Nonstop spark, обидва огляди підписників NS bubblegum).
- **Разом із ТТХ успадковується `availability`.** Дружні огляди показують оцінку доступності основного автора (питання 2).
- **Фільтри `/reviews` змінилися.** Не власні огляди тепер потрапляють у фільтри за газом, виробником банки, підсолоджувачами та «без цукру», а дропдауни показують більше варіантів для дружніх і підписницьких оглядів.
- **`/stats` рахує напої, а не огляди.** Серед 507 опублікованих оглядів 406 унікальних напоїв; «без цукру» — 31 напій замість 49 оглядів. Для продукту з перекриттями (кофеїн 30 / 32, US / UA) запис бере значення того огляду, що трапився першим.
- **OG-картинки змінених оглядів перерендеряться один раз.** Їхні `cacheKey` будуються зі злитих даних, тож перший білд після міграції буде повільнішим за звичайний інкрементальний.
- **Порядок деплою: спершу `site`, потім `main`.** Мігровані огляди більше не мають власного `types`, а це поле обов'язкове. Старий сайт без підтримки продуктів на новому `main` не збереться. Нічний publish бере обидві гілки, тож пушити `main` можна лише після `site`.
- **`astro dev`**: зміни в продукті з'являються в оглядах лише після перезапуску dev-сервера.

### Obsidian

- **Масові зміни поза Obsidian він може пропустити.** Після міграції у відкритому Obsidian 45 зі 183 змінених оглядів лишились зі старими властивостями: file watcher на Windows пропустив частину подій. Bases і пошук показували старий frontmatter (без `product`, зі старими `types`/`brand`), хоча на диску файли були нові. Лікується перезавантаженням (`obsidian command id=app:reload` або Ctrl+R / «Reload app without saving»). Після будь-якого скрипту, що змінює багато файлів (`--strip`, міграція), Obsidian варто перезавантажити.
- **Перевірка:** `tsc` і `astro check` без помилок; `astro sync` на реальному контенті після міграції проходить; повний білд з картинками (5514 зображень) до кінця не доганявся. `eslint` на `content.config.ts` скаржиться на `_digest` — це було й до змін.

## 7.3. Що лишилось

- Redbull winter / glacier edition — вирішити й мігрувати.
- Заповнити з етикетки UA-продукти ринкових версій (Viking berry, nitro cosmic peach).
- Дописати кофеїн (та інші дані з етикетки) в `monster-ultra-golden-pineapple`.
- Вирішити, чи чистити власні огляди через `--strip` (тоді Bases мають брати ТТХ з продукту).
- Вирішити відкриті питання нижче, насамперед `taste` і `availability`.

## 8. Відкриті питання

1. **`taste`: офіційний смак чи враження?** Зараз поле змішує обидва: для Monster nitro cosmic peach Sanb_s і Super_skrull пишуть `peach, can`, own — `peach, sugar`; Sanb_s до кактуса додає `plastic`; own до Hell peach-lemon — `tutti-frutti`. Варіанти:
   - `taste` (офіційний, з пакування) → у продукт; суб'єктивні теги → нове поле огляду (напр. `notes` / `perceivedTaste`);
   - або `taste` лишається в огляді, як зараз.

   *Під час міграції (§ 7.1):* у продукт іде `taste` власного огляду, а розбіжні смаки дружніх оглядів вважаються помилками й прибрані. Поле, як і раніше, можна перекрити в огляді. Окреме поле для суб'єктивних тегів не заводили.
2. **`availability`** — властивість продукту, але оцінка суб'єктивна і змінюється з часом (вже є `availability_new`). Лишити в продукті одне значення від основного автора?
3. **`favorite`** — точно поле огляду (хто саме любить). Чи потрібне агреговане «улюблене» на рівні продукту?
4. **Сторінка продукту на сайті** — чи потрібна окрема сторінка (`/drinks/<product>`) з ТТХ і списком оглядів, чи достатньо нинішньої групи на `/drinks` + ТТХ у кожному огляді?
5. **Кого вважати джерелом правди, коли власного огляду немає** (як для Monster ultra golden pineapple)? Пропозиція: продукт заповнює редактор з етикетки/listex, а не автор огляду.

   *Під час міграції:* джерело — власний огляд. Продукти без власного огляду (Monster ultra golden pineapple) і UA-продукти ринкових версій заповнені лише тим, що було в дружніх оглядах.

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
