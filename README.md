[![The cover of the Space Tourism Analysis & Design document](images/00-analysis-and-design.png)](docs/analysis-and-design.pdf)

**[Read the Analysis & Design document (PDF)](docs/analysis-and-design.pdf)** · 44 pages, with the analysis, the design of the cleaning pipeline, the report and how each figure was validated

# Space tourism bookings: a cleaning pipeline and a one-page Power BI overview

A booking extract of 10,180 rows and 31 columns landed in SQL Server with duplicate bookings, an age column running from -5 to 999, dates in several formats, and a rating column that only means anything for flights that have already happened. Reported straight from that table, every total would have been wrong.

This repository is the work that fixed it. `app.py` extracts the raw table, profiles it, applies the cleaning rules, profiles the result again column by column so each rule can be checked against the column it changed, and writes the cleaned table back to SQL Server. On top of the cleaned table sits a one-page Power BI report that answers how many bookings hold, who is flying, and which providers, channels and seat classes carry the money.

[![The cover of the Space Tourism case study](images/00-cover.png)](docs/case-study.pdf)

**[Read the case study (PDF)](docs/case-study.pdf)** · 7 pages, with the pipeline, the numbers and the limits

That case study is a finished PDF with no source behind it, so it stays as it was published. The Analysis & Design document registers two figures in it that do not hold up: 20,027 missing cells, where the notebook's own profile sums to 19,947, and implied rates of EUR 10.92 and GBP 10.91, where the profile gives 10.948 and 10.362. Where the two disagree, the document carries the correction.

| | |
| --- | --- |
| Rows in | 10,180, of which 10,000 are distinct `booking_id` values |
| Rows out | 9,020 |
| Columns | 31 in, 29 out |
| Rows removed | 1,160, 11.4% of the extract |
| Missing cells | 20,027 in the case study, across 13 columns; 19,947 by the profile's own sum, as the Analysis & Design document shows |
| Output table | `dbo.[space tourismB_clean]` in the same database |

![The one-page Power BI report over the cleaned table.](screenshots/01-dashboard-overview.png)

*The one-page Power BI report over the cleaned table.*

**Dashboard PDF:** [`dashboard/Space-Tourism-Dashboard.pdf`](dashboard/Space-Tourism-Dashboard.pdf) · Static PDF of the 1-page Power BI report, exported 11 December 2026.


**The question.** A booking table is only as good as its worst column: how many rows are real, which blanks mean no value, which numbers are impossible, and which spellings are the same category?

**What it found.**
- The run took 10,180 rows to 9,020: 180 exact duplicates and 979 price outliers out, age from -5 to 999 pulled back to 18 to 87, and 16 spellings of four booking states collapsed to four.
- `post_flight_rating` is empty for most rows by design: 1,342 of the 9,020 carry a rating, so any average rating is an average of those 1,342 and not of the whole table.

**Running it.** `pip install -r requirements.txt`, then `streamlit run app.py`; it needs a SQL Server instance with the raw table, and the sidebar takes the connection.

## What is in this repository

```
README.md                                this file
data/1-space_tourism_bookings_clean.csv  the cleaned table, 9,020 rows, as the Power BI model holds it
images/00-analysis-and-design.png        the cover of the Analysis & Design document
docs/analysis-and-design.pdf             the Analysis & Design document, 44 pages
images/00-cover.png                      the cover of the case study
app.py                                   the Streamlit app: extract, profile, clean, re-profile, load
requirements.txt                         the packages app.py imports
docs/case-study.pdf                      the written case study, 7 pages
screenshots/                             the profile, the cleaning run, before and after, and the dashboard
```

`data/1-space_tourism_bookings_clean.csv` is the cleaned table, not the source. It is what the recorded cleaning run wrote to `dbo.[space tourismB_clean]`, extracted row for row from the model inside `dashboard.pbix`: 9,020 rows by 30 columns, one row per booking, 9,020 distinct `booking_id` values. The 30th column is `Age Group`, which the Power BI model adds; the cleaning itself wrote 29. The raw 10,180-row extract it was cleaned from is still not published, so this file is the output of the cleaning and cannot stand in for its input.

The Power BI file itself (746 KB) is not in this repository. `screenshots/01-dashboard-overview.png` is the page inside it.

## The problem

A booking table is only as good as its worst column. Before anything could be charted, the raw extract had to answer four questions: how many rows are real, which empty cells mean "no value" and which mean "not applicable yet", which numbers are impossible, and which of the spellings of the same category are the same category.

The extract was built as a test of exactly that. It is generated rather than exported from a live booking system, and the app's sidebar records that 180 exact duplicate rows were injected on purpose. The defects below are therefore deliberate, and the pipeline is judged on whether it finds all of them.

## The input

One table, `dbo.space_tourism_bookings`, in a SQL Server database named `space tourism bookings`. One row per booking, 31 columns:

- **Identity:** `booking_id`
- **Passenger:** `passenger_name`, `age`, `nationality`, `medical_conditions_disclosed`, `previous_spaceflights`, `loyalty_tier`
- **Flight:** `launch_provider`, `launch_site`, `destination`, `seat_class`, `crew_size`, `launch_date`
- **Commercial:** `currency`, `ticket_price_usd`, `price_local_currency`, `payment_method`, `booking_channel`, `discount_code_used`, `referral_source`, `booking_created_at`
- **Operations:** `training_hours_completed`, `gforce_tolerance_score`, `health_clearance_score`, `spacesuit_size`, `luggage_weight_kg`, `insurance_purchased`
- **Outcome:** `booking_status`, `post_flight_rating`, `special_requests`, `agent_notes`

Six destinations, five seat classes, 24 launch providers and 24 launch sites appear in the data, which is what makes the category cleanup matter rather than being cosmetic.

## What the profile found

**The dollar sign on every money figure below is the report's label, not a recorded currency.** The report shows the summed column with a dollar sign and names it `ticket_price_usd`, but that column and `price_local_currency` do not reconcile at one rate per currency (screenshot 11), so the currency is the report's label, not something this repository checks.

`df.isnull().sum()`, `df.describe()`, `df.describe(include='O')` and a count plot per category, run on the raw table (screenshots 02 to 08):

- **Duplicates.** 10,180 rows against 10,000 distinct `booking_id` values.
- **Missing values in 13 of the 31 columns,** 20,027 cells in total: `post_flight_rating` 8,662, `discount_code_used` 5,767, `special_requests` 1,012, `luggage_weight_kg` 733, `training_hours_completed` 608, `gforce_tolerance_score` 516, `health_clearance_score` 515, `age` 507, `ticket_price_usd` 408, `spacesuit_size` 407, `price_local_currency` 316, `nationality` 291, `insurance_purchased` 285.
- **Impossible values.** `age` reached -5 at the bottom and 999 at the top. A single `ticket_price_usd` reached $14.46bn. `luggage_weight_kg` contained zeros, and `gforce_tolerance_score` and `health_clearance_score` ran past their ceilings.
- **Dates.** `launch_date` and `booking_created_at` arrived in mixed formats, and some bookings were created after the launch they book, which is a lead time of minus something.
- **Category text.** `booking_status` held 16 distinct spellings of four states: `Confirmed`, `CONFIRMED`, `cancelled`, `Pending Payment`, `pending payment`, `WAITLISTED` and the rest. `nationality` had 63 distinct values including `Indian` and `indian`. Provider names carried stray spaces (`" Virgin Galactic "`).
- **Structural missingness.** `post_flight_rating` is empty for 8,662 rows because a booking only earns a rating once it has flown. Filling all 8,662 would have invented opinions about flights that never happened, so the pipeline fills it only where a rating should already exist, meaning a confirmed booking whose launch date has passed, and leaves every other row empty.
- **Two price columns in different currencies.** `ticket_price_usd` and `price_local_currency` do not convert at one rate per currency: the implied rate averages 12.66 for USD, 18.62 for AED, 10.92 for EUR, 10.91 for GBP and 152.17 for JPY (screenshot 11). The pipeline reports that spread rather than silently "fixing" prices.

## The cleaning pipeline

`app.py` is a Streamlit app with a sidebar connection form and four steps: `Load Data` reads the source table, `Run Cleaning` applies the rules below, the next tab profiles the cleaned table column by column against the raw one, and the last writes the result to `dbo.[space tourismB_clean]`. The outliers the IQR rule removes are kept in the session so they can be inspected rather than just deleted.

| Step | Rule |
| --- | --- |
| Drop columns | `special_requests`, `agent_notes`, `discount_code_used` |
| Remove duplicates | Exact duplicate rows |
| Missing nationality | Filled with `unknown` instead of dropping the row |
| Range validation | `age` in [18, 90], `gforce_tolerance_score` ≤ 10, `health_clearance_score` in [0, 100], `post_flight_rating` in [1, 5], `previous_spaceflights` ≥ 0, `luggage_weight_kg` ≠ 0. Invalid values become missing, then get imputed |
| Imputation | Mean for continuous columns, mode for `spacesuit_size`, `luggage_weight_kg` and `previous_spaceflights`, `False` for `insurance_purchased` |
| Dates | Both date columns parsed to one datetime type, missing dates filled with the most common date |
| Feature engineering | `days_before_launch` = `launch_date` − `booking_created_at`, and bookings with a negative lead time are removed |
| Text | Trimmed, lowercased and whitespace-collapsed across every text column except `booking_id` |
| Rating | Imputed only for confirmed bookings whose launch date has passed. Every other row stays empty on purpose |
| Outliers | IQR rule on `age`, `ticket_price_usd`, `training_hours_completed`, `gforce_tolerance_score`, `health_clearance_score`, `luggage_weight_kg` |
| Rounding | Whole numbers for `age`, `training_hours_completed` and `previous_spaceflights`, 1 decimal for the rating, 2 for the scores and the luggage weight |

Each rule carries a note that the cleaned profile shows next to the column it changed, so a reader of the app sees why a column looks the way it does.

## The output

The recorded run took the table from 10,180 rows to 9,020 and wrote all 9,020 into `dbo.[space tourismB_clean]`. Those figures are counted from the table itself rather than read off a screenshot: the model inside `dashboard.pbix` holds the cleaned table as it was loaded, 9,020 rows with 9,020 distinct `booking_id` values and 7,678 missing cells, every one of them in `post_flight_rating`. Screenshots 09, 10 and 18 record the same run. The last note on this page explains how that run differs from a run of `app.py`. 1,160 rows left the table, 11.4% of the extract: the 180 duplicates and 979 rows flagged as price outliers account for 1,159 of them, and the last row went on the negative-lead-time rule.

What changed, column by column:

| | Raw | Cleaned |
| --- | --- | --- |
| Rows | 10,180 | 9,020 |
| Columns | 31 | 29 |
| `age` range | -5 to 999 | 18 to 87 |
| `ticket_price_usd` maximum | $14.46bn | $200.5M |
| `booking_status` | 16 spellings of four states | `confirmed`, `cancelled`, `waitlisted`, `pending payment` |
| `nationality` | 63 values including `Indian` and `indian`, 291 blanks | lowercase throughout, `unknown` in place of blanks |
| `days_before_launch` | does not exist | 15 to 899 days, median 448 |
| Missing cells | 20,027 | 7,678, all of them `post_flight_rating` |

The app keeps a before-and-after pair for every numeric and categorical column (screenshots 13 and 15), so each rule can be checked against the column it touched rather than taken on trust. The log-transformed view (screenshots 12 and 14) exists because the price and lead-time columns stay right-skewed after cleaning, and the shape is easier to read on a log scale.

Two things the cleaned profile shows that the raw one could not. `post_flight_rating` is still empty for most rows by design: 1,342 of the 9,020 carry a rating, so any average rating is an average of those 1,342 and not of the whole table, and some of the 1,342 were filled with the mean of the reported ones rather than reported by a passenger. And `crew_size` moves against `ticket_price_usd` at -0.676, the strongest relationship among the numeric columns: the larger the crew, the cheaper the seat. Both of those are counted from the cleaned table, not read off a chart.

## The dashboard

![The overview page of the space tourism report](screenshots/01-dashboard-overview.png)

One page, `Overview`, on a dark theme with a title bar and three slicers: Year, nationality and Launch Site. Six cards across the top, then bookings by month, the age split, revenue by booking channel, revenue by seat class, revenue by month, revenue by launch provider, and four gauges for booking status.

**The cards.** 9.02K bookings, $306.09bn revenue, an average ticket price of 33.93M, an average rating of 4.4 and an average G-force tolerance of 7.18.

**Status.** Confirmed 65%, Cancelled 12%, pending Payment 8%, Waitlisted 14%. The four gauges round to 99%, not 100%.

**Who is flying.** 36-45 is the largest age group at 33%, then 46-60 at 31%, 26-35 at 20%, 18-25 at 9% and 60+ at 7%. On the cleaned data, 57.7% of passengers have flown before and 42.3% are on their first flight.

**Which channel brings the money.** The company website first at $138.18bn, then travel agents at $74.34bn, corporate partner programs at $57.42bn and referrals at $36.14bn. Those four add to $306.08bn against the $306.09bn card.

**Which seat class.** Economy orbit $140bn, window pod $68bn, zero-g deluxe $61bn, lunar suite $23bn and VIP command deck $14bn, which adds to $306bn.

**Which provider.** Five rows are fully visible in the provider table: spacex $85,839,000,332.6, blue origin $68,430,992,363.5, axiom space $42,480,266,616.0, orbital assembly $32,209,701,535.2 and rocket lab $18,663,154,884.0. Together they are $247.62bn, 80.9% of the $306,085,481,412.0 total row. The sixth provider, virgin galactic, is cut off at the visible edge of the table; counted from the cleaned table it is $58,462,365,680.6.

**How the year runs.** The revenue waterfall runs on twelve month-name buckets between $22bn and $28bn, which add to the $306bn total within the rounding of the labels. The page's bookings-by-year-and-month line is not quoted here: its monthly points sit between 47 and 80, and points at that level cannot add up to the 9,020 the card reports, so that visual is not counting the same thing as the card.

## Two figures to read carefully

**The revenue total.** $306.09bn is what the model computes, and it is consistent with the page around it: 9,020 bookings at an average ticket price of 33.93M is $306bn. Two things are worth knowing before quoting it. First, the card adds up the ticket price of every row in the cleaned table, so the 12% cancelled, 8% pending payment and 14% waitlisted bookings are inside the total. The page has no status filter, and the channel, seat-class and provider breakdowns each add to the same figure, so none of them is restricted to confirmed flights. Read it as the value booked, not the value collected. Second, the ticket prices run in the tens of millions each because the data is generated, so the total measures the generated price field rather than a market. It is good for comparing providers, channels and seat classes against each other, and for nothing else.

**The Revenue% card.** It reads 100.0% because the measure divides total revenue by total revenue. It carries no information, and it is left in the screenshot exactly as the report stands.

## Where the figures come from

Numbers that describe the cleaned table are counted from the table itself. The model inside `dashboard.pbix` holds it as it was loaded, and `data/1-space_tourism_bookings_clean.csv` is that table extracted from the model, so a clone can recompute every cleaned-side figure on this page: 9,020 rows and 9,020 distinct `booking_id` values, 7,678 missing cells all in `post_flight_rating`, 1,342 rated rows, `age` from 18 to 87, `ticket_price_usd` topping out at $200,511,200, `crew_size` against price at -0.676, revenue of $306,085,481,412.0, the four channel totals, the five seat-class totals, and the provider rows.

Numbers that describe the raw table still come from the screenshots in `screenshots/`, because the raw extract is not in this repository: the profile in screenshots 02 to 08, the duplicate count, the missing-cell counts, the impossible values and the 16 spellings of four states. Screenshots 09, 10, 16, 17 and 18 record the cleaning run and the before-and-after profiles. Nothing is estimated or rounded to a nicer number. Where a chart shows a rounded label, the label is what is quoted.

One gap worth naming. The run in the screenshots flagged outliers on `ticket_price_usd` alone, while `app.py` applies the IQR rule to six numeric columns. Running the app as it stands will remove more rows than the 9,020 recorded here, and the size of that difference has not been measured, so that row count belongs to the run shown and not to a fresh one.

## Running it

```
pip install -r requirements.txt
streamlit run app.py
```

The app needs a SQL Server instance holding the raw table. Its defaults are `.\SQLEXPRESS`, database `space tourism bookings`, source table `space_tourism_bookings` and target table `space tourismB_clean` (with a space); all four are editable in the sidebar. No connection string or credential is stored in this repository.

### Pointing it at your own instance

Every default is read from an environment variable first, so a machine can be aimed at its own instance without editing `app.py`. The sidebar fields start from these values and can still be changed for a run.

| Variable | Default |
| --- | --- |
| `SPACE_TOURISM_SERVER` | `.\SQLEXPRESS` |
| `SPACE_TOURISM_DATABASE` | `space tourism bookings` |
| `SPACE_TOURISM_SOURCE_TABLE` | `space_tourism_bookings` |
| `SPACE_TOURISM_TARGET_TABLE` | `space tourismB_clean` |
| `SPACE_TOURISM_DRIVER` | `ODBC Driver 18 for SQL Server` |
| `SPACE_TOURISM_USER`, `SPACE_TOURISM_PASSWORD` | unset |

With `SPACE_TOURISM_USER` set the connection uses SQL authentication; with it unset it uses Windows authentication (`Trusted_Connection`), which needs a Windows host. Credentials are read from the environment only: they are never typed into the sidebar and never stored here.

Table names are quoted before they go into the query, so the space in `space tourismB_clean` reads correctly and a schema-qualified name such as `dbo.space_tourism_bookings` also works.

### What cannot be reproduced without the source database

The raw table is not published, so the cleaning itself cannot be reproduced. The app has nothing to extract until `dbo.space_tourism_bookings` exists in a database of its own. What a clone can now do is recompute every number that describes the cleaned table, because `data/1-space_tourism_bookings_clean.csv` is that table, extracted from the model in `dashboard.pbix`. What it cannot do is run the rules over the 10,180-row input, or check that the cleaning removed the 1,160 rows it says it removed. Those raw-side numbers are the ones that still rest on the screenshots in `screenshots/`, which record the run against the original database.

One spelling note: `app.py`, this README and the Analysis & Design document name the cleaned table `space tourismB_clean`, with a space, which is the name the recorded run wrote. The case study spells it `space_tourismB_clean`, with an underscore, in one sentence.

---

Code in this repository is [MIT licensed](LICENSE). The written documents and images are © 2026 Adham Reda.
