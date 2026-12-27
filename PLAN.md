# PLAN

## Goal

I'm a beginner. Build a project that tests which details in a startup's first
SEC Form D filing predict that it raises money again within 24 months.

Do one phase at a time, explain it in plain English, show real output, and wait
for my OK.

## Phases

1. **FEASIBILITY**: download a few quarters of the SEC's official Form D data.
   Show what it contains, how to filter out funds and real estate, and how many
   tech startups remain. Recommend continue, change, or stop.
2. **DATA**: find first-time filers from 2016 to 2023 and check for a later,
   separate raise within 24 months. Don't count amendments as new raises.
3. **MODEL**: use only facts known on the filing date. Train on older years and
   test on newer ones. Compare a simple rule, a basic model, and one stronger
   model.
4. **RESULTS**: say honestly whether any model beats the simple rule.
5. **FACT SHEETS**: score recent filings and make one-page fact sheets for the
   top 10, with a source for every fact. Leave the opinion section blank for me.

## Rules

- Score companies, not people.
- Don't scrape LinkedIn or show personal contact details.
- Never invent data.
- State clearly that raising again isn't the same as success, and that some
  startups never file.
- Don't build a website yet.

## Status

| Phase | Status |
|---|---|
| 1. Feasibility | Done: continue with four changes ([report](reports/PHASE1.md)) |
| 2. Data | Done: 12,025 first-time filers, 29.5% raised again ([report](reports/PHASE2.md)) |
| 3. Model | Done: both models rank a little better than the simple rule ([report](reports/PHASE3.md)) |
| 4. Results | Done: yes, both models beat the simple rule, but only by a little ([report](reports/PHASE4.md)) |
| 5. Fact sheets | Done: ten one-page sheets; the opinion boxes were later replaced by "My take" on the site ([report](reports/PHASE5.md)) |
| 6. More data (added later) | Done: director counts helped a little on 2024 startups; promising, not proven ([report](reports/PHASE6.md)) |
| 7. Outside data (added later) | Done: grants and Y Combinator cover too few startups to help ([report](reports/PHASE7.md)) |
| 8. Extra checks (added later) | Done: 36 months, 95% ranges, raises under $2M, venture totals ([report](reports/PHASE8.md)) |
| 9. Quick second filings (added later) | Done: ignoring second filings within 90 days doesn't change the finding ([report](reports/PHASE9.md)) |
