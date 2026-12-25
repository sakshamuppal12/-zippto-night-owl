# Zippto Night Owl
India AI Open · Data Analyst (Gen AI) · Saksham Uppal

[Open the live dashboard](https://zippto-night-owl-saksham.streamlit.app/) · [Read the CFO memo and analysis](Night-Owl.pdf) · [Check the 12 SQL answers](data/answers.csv)

A night delivery earned ₹48.71 after rider and packaging costs. Its share of store costs was ₹70.23. That ₹21.52 shortfall is why more orders alone aren't enough to justify the fee waiver.

## Three things to try

1. Compare Bengaluru with Hyderabad on the Night view. Look at the store allocation on the Break-even tab. Both cities pay the same rider rate, but the shift cost is spread across fewer deliveries in Hyderabad.
2. Reset the filters. In Break-even, move volume from 33 to 48 deliveries and leave the average fee unchanged. Watch the shift cross into profit. This is a pricing scenario, not a prediction of how buyers will respond.
3. Open Fee experiment and switch to the interval view. Compare the first and last weeks. The offer increased orders over eight weeks, but the gap was almost gone by week eight.

## Run the dashboard
Use Python 3.12 from this directory. The prepared data is included.

```sh
python -m pip install -r requirements.txt
python test_app.py
python -m streamlit run app.py
```

The dashboard opens on Night. Change city, launch week or assignment to narrow the cohort. Hourly detail uses IST. Repeat counts distinct buyers with at least two selected deliveries divided by all selected buyers. The question box supports one metric at a time, e.g. “night margin in Hyderabad” or “lowest margin by city”. Use top filters for complex selections. It is a keyword lookup with no API key.

## Reproduce
Download the [official v1.1 ZIP](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) and extract the CSV and JSON files directly inside raw/ beside build.py. Keep raw/ local. Run these commands from the repository root.

```sh
python build.py
python test_app.py
```

- build.py normalises the ledger, checks joins, generates the full store calendar and prints diagnostics, sensitivities and forecast comparisons. The PDF is a static snapshot of the original v1.1 analysis.
- answers.sql has one SQLite statement per line in the official order. build.py populates four temporary tables in memory and executes the queries. The resulting [answer table](data/answers.csv) stores SQL alongside the outputs. Q12 reports free, control and percentage lift in that order.
- data/tests.csv contains assigned-user estimates. All amounts are INR. Delta is free minus control. Low and High are pointwise 95% bounds. The conversion row uses percentages and percentage-point differences.
- aggregate.py exports only group totals and repeat rates for supported filter combinations. No customer keys or individual purchases are published.
- AI helped draft the analysis and software. The report documents checks and a corrected error.

Night is [00:00,04:00) IST from 28 September 2026 onward. The primary margin follows cost_sheet.json exactly. See page 3 for a refund sensitivity. The experiment identifies the effect of the offer under the observed service, with possible interference via shared stores.
