# Why did our recurring revenue drop?

A data pipeline that an AI agent built with Tarn, as YAML files you can read
and review. It turns billing exports, CRM exports, an app's Postgres and
exchange rates into monthly recurring revenue (MRR), and serves the metrics to
agents over MCP.

**The whole project is these three:**

| | What it is | Start with |
| --- | --- | --- |
| [`config.yml`](config.yml) | Where the data comes from, where it goes and what gets loaded | `sources` and `pipelines` |
| [`catalog/`](catalog) | 14 dbt models, one YAML file each with its SQL, description and tests | [`fct_mrr_monthly`](catalog/gold/fct_mrr_monthly.yml), the revenue logic |
| [`semantic/`](semantic) | 13 metrics that agents can query, as an [Apache Ossie](https://github.com/apache/ossie) semantic model with its own tests | [`revenue.yml`](semantic/revenue.yml) |

Everything else is in [`demo/`](demo): the made-up data, the prompts, the
dashboards and the server setup.

## How it fits together

```mermaid
flowchart TB
  agent["AI agent<br>with Tarn's skills"] -->|writes| files["YAML files<br>config.yml, catalog/, semantic/"]
  files -->|tarn validate, then run| pipeline

  subgraph pipeline["Pipeline, on your machine or any orchestrator"]
    direction LR
    sources["Sources<br>billing and CRM exports,<br>app Postgres,<br>exchange rate API"] -->|dlt| bronze["Bronze<br>7 raw tables"]
    bronze -->|dbt| silver["Silver<br>11 models"]
    silver -->|dbt| gold["Gold<br>2 fact tables,<br>1 date dimension"]
  end

  pipeline -->|gold tables, copied into the image| cloud

  subgraph cloud["MCP server, on Google Cloud Run"]
    direction LR
    copy["Gold tables"] --> ossie["Apache Ossie model<br>13 metrics"] --> mcp["Tarn MCP server<br>read-only, no SQL"]
  end

  cloud -->|answers| client["Claude or another MCP client"]
```

- **The agent writes files and runs commands.** `tarn validate` and
  `tarn semantic validate` check the files, and `tarn run-layers --test` runs
  the 70 dbt tests on the data.
- **The pipeline runs where you want.** Here it ran on one machine and wrote
  Parquet files. Any scheduler that can run a command can run it.
- **Cloud Run only answers questions.** It has the finished gold tables and the
  semantic model, and never runs the pipeline.

## What is in the catalog

| Layer | Models |
| --- | --- |
| [Silver](catalog/silver) | 11 models. [`int_customers`](catalog/silver/int_customers.yml) makes one row per real customer across the three systems. [`int_fx_rates_daily`](catalog/silver/int_fx_rates_daily.yml) fills weekends and holidays with the last published rate |
| [Gold](catalog/gold) | [`fct_mrr_monthly`](catalog/gold/fct_mrr_monthly.yml): one row per customer and month, with the MRR movement, the reason for leaving and the usage trend. [`fct_mrr_currency`](catalog/gold/fct_mrr_currency.yml): one row per month and currency, with the change split into customers and exchange rate. [`dim_date`](catalog/gold/dim_date.yml): one row per day, joined to both |

Bronze has no models: it is the 7 raw tables that `config.yml` loads with dlt.

## Ask the live server

The MCP server is online, with no login. Agents see the metrics and their
definitions, and have no SQL access.

```
https://revenue-mcp-412531595979.europe-west1.run.app/mcp
```

- **Claude:** add it on the [connectors page](https://claude.ai/customize/connectors)
  as a custom connector, with "No sign-in".
- **Claude Code:** `claude mcp add --transport http revenue https://revenue-mcp-412531595979.europe-west1.run.app/mcp`

The data ends on 30 November 2026. Two questions to try:

- "Why did recurring revenue drop in November 2026, and which customers caused
  it?" MRR fell €10,893, mostly because three customers left over missing
  single sign-on.
- "Has MRR in dollars moved in 2026 because of customers or because of the
  exchange rate?" Both: customers added $15,429, and the weaker euro took
  $9,300 of it away.

You can also ask Claude for a dashboard. This one was made in Claude and gets
every number from the MCP server when someone opens it:

![A revenue dashboard in Claude: MRR in euros, what moved it each month, the dollar change split into customers and exchange rate, and who left in November 2026](demo/claude-dashboard.png)

The dashboard in our demo video is an earlier one:
[a single HTML page](demo/dashboard.html) that an agent built over MCP from
[one prompt](demo/prompts/dashboard.txt).

## How the agent built it

It got two prompts: [the pipeline](demo/prompts/pipeline.txt) (5.3 minutes,
$1.24), then [the exchange rates](demo/prompts/currencies.txt) (3.3 minutes,
$1.00). What it had to notice by itself:

- Six customers moved to a second billing account in November. Counted per
  account, that looks like €6,390 of churn and the same amount of new business.
- 18 customers are in the CRM twice, with differently written domains.
- Trials and the company's own test accounts are in the billing export.

**The company and its data are made up** by [`generate.py`](demo/generate.py),
with these problems planted, so [the right answer](demo/app/truth.json) is
known. The agent never saw that file. Only the exchange rates are real: they
are the European Central Bank's, from the free
[Frankfurter API](https://frankfurter.dev).

The files are as the agent wrote them, except for local paths, the project ID
and a shorter layout in `semantic/revenue.yml`. The prompts say `exports/`,
which is now `demo/exports/`.

## Run it

Tarn is closed source for now, so this part needs a Tarn license key, plus
Docker for the app database and internet access for the exchange rates. Run
every command from the folder with `config.yml`.

```bash
cp demo/.env.example .env
docker compose -f demo/docker-compose.yml up -d --wait   # the app's Postgres on localhost:5439
cp /path/to/license.key .

tarn run-layers config.yml --test      # bronze, silver, gold and 70 data tests
tarn semantic test                     # 8 passed, 0 failed
tarn app                               # look at the layers, tests and lineage

tarn semantic mcp --name revenue --print-config > .mcp.json   # then start `claude` here
```

[`demo/DEPLOY.md`](demo/DEPLOY.md) shows how the MCP server is hosted on Google
Cloud Run.
