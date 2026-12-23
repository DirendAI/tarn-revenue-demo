# Host the MCP server for anyone to try

This puts the demo at `https://revenue-tarn.dirend.ai/mcp`, open to any MCP
client without a login. It takes about 15 minutes and one small server.

The server holds only the finished gold table and the semantic model: no
database, no pipeline and no raw data.

## You need

- **A server** with Docker, a public IPv4 address, at least 2 GB of RAM and
  10 GB of free disk. The cheapest Hetzner Cloud plan with 2 GB is enough.
  Open ports 22, 80 and 443, and run nothing else on 80 and 443.
- **A DNS record:** type `A`, name `revenue-tarn`, pointing at the server.
  In Cloudflare, choose **DNS only** (grey cloud). Behind Cloudflare's proxy
  all visitors would share one rate limit.
- **A GitHub token:** fine-grained, with *Contents: Read-only* on
  `DirendAI/tarn`. It is used only to build the image. The running containers
  don't have it.

## Start it

On the server:

```bash
curl -fsSL https://get.docker.com | sh            # skip if Docker is installed
git clone https://github.com/DirendAI/tarn-revenue-demo.git /opt/revenue-demo
cd /opt/revenue-demo/deploy
cp .env.example .env && chmod 600 .env
nano .env                                         # set GITHUB_TOKEN
docker compose up -d --build                      # a few minutes the first time
```

Caddy gets the HTTPS certificate on its own once DNS points at the server.

## Check it

Open `https://revenue-tarn.dirend.ai`. It shows the MCP URL and two sample
questions. Then add `https://revenue-tarn.dirend.ai/mcp` to Claude as a custom
connector, without authentication, and ask the first question. The answer
should say that MRR fell by €10,893, from €111,999 to €101,106.

## What visitors can do

- List the semantic model and query its 8 metrics. There is no SQL tool, and
  nothing can be written.
- 60 requests a minute each, 10 seconds per query and 64 KB per request.
- The container is read-only, runs without root and has 512 MB of memory.

To see what people ask for, read the query log. It has the metrics and
dimensions of each query, but not the visitor's question or address:

```bash
docker compose exec mcp sh -c 'cat /state/logs/*.log'
```

## Later

- **Update:** `git pull && docker compose up -d --build`
- **Stop:** `docker compose down`, then delete the DNS record.
- **New numbers:** after running the pipeline again, copy
  `lake/gold/fct_mrr_monthly/data.parquet` into `deploy/gold/fct_mrr_monthly/`.
