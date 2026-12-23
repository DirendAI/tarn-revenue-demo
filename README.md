# Why did our recurring revenue drop?

A Tarn project that an AI agent built from
[one prompt](prompts/pipeline.txt). It joins billing exports, CRM exports and
an app's Postgres into monthly recurring revenue (MRR), split into new,
expansion, contraction and churn, and serves the metrics to agents over MCP.

**The company and all its data are made up** by [`generate.py`](generate.py).
The problems in the data are planted, so the right answer is known:
[`app/truth.json`](app/truth.json). The agent never saw that file.

![The dashboard an agent built over MCP](dashboard.png)

## What the agent built

| Layer | Where | What |
| --- | --- | --- |
| Bronze | [`config.yml`](config.yml) | 6 raw tables: 4 CSV exports and 2 Postgres tables, loaded with dlt |
| Silver | [`catalog/silver/`](catalog/silver) | 9 dbt models. [`int_customers`](catalog/silver/int_customers.yml) makes one row per real customer across the three systems |
| Gold | [`catalog/gold/`](catalog/gold) | [`fct_mrr_monthly`](catalog/gold/fct_mrr_monthly.yml): one row per customer and month, with the MRR movement, the reason for leaving and the usage trend |
| Semantic | [`semantic/`](semantic) | 8 metrics in an [Apache Ossie](https://github.com/apache/ossie) semantic model, with 3 tests |

Every model is one YAML file with its SQL, its description and its tests: 46
data tests in total. The build took 5.3 minutes and $1.24 of agent time.

What it had to notice by itself:

- Six customers moved to a second billing account in November. Counted per
  account, that looks like €6,390 of churn and the same amount of new business.
- 18 customers are in the CRM twice, with differently written domains.
- Trials and the company's own test accounts are in the billing export.

## Files to read first

1. [`prompts/pipeline.txt`](prompts/pipeline.txt): the prompt, word for word
2. [`catalog/silver/int_customers.yml`](catalog/silver/int_customers.yml): how customers are matched
3. [`catalog/gold/fct_mrr_monthly.yml`](catalog/gold/fct_mrr_monthly.yml): the MRR logic and the tests that check it against raw billing
4. [`semantic/revenue.yml`](semantic/revenue.yml): what agents can query

The files are as the agent wrote them, except that local paths in
`config.yml` now use `${PWD}` and the generated project ID is gone.

## Ask it, or build a dashboard

Tarn's MCP server is connected to the Ossie semantic model. An agent sees the
metrics and their definitions, and has no SQL access.

- [`prompts/question.txt`](prompts/question.txt): "Why did recurring revenue
  drop last month, and which customers caused it?" Answer: MRR fell €10,893,
  mostly because three customers left over missing single sign-on.
- [`prompts/dashboard.txt`](prompts/dashboard.txt) produced
  [`dashboard.html`](dashboard.html) in 55 seconds for $0.19. It is a snapshot
  and does not refresh itself.

## Run it

Tarn is closed source for now, so this part needs a Tarn license key, plus
Docker for the app database. Run every command from this folder.

```bash
cp .env.example .env
docker compose up -d --wait            # the app's Postgres on localhost:5439
cp /path/to/license.key .

tarn run-layers config.yml --test      # bronze, silver, gold and 46 data tests
tarn semantic test                     # 3 passed, 0 failed
tarn app                               # look at the layers, tests and lineage

tarn semantic mcp --name revenue --print-config > .mcp.json   # then start `claude` here
```

## Host the MCP server

[`DEPLOY.md`](DEPLOY.md) puts it on Google Cloud Run, so anyone can connect an AI
assistant and ask questions about this data.
