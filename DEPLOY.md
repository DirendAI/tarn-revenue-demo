# Host the MCP server on Google Cloud Run

This gives the demo a public URL that anyone can add to an MCP client, without
a login. Cloud Run handles HTTPS and stops the server when nobody uses it.

The image holds only the finished gold table and the semantic model: no
database, no pipeline and no raw data.

## You need

- A Google Cloud project with billing turned on.
- A GitHub token: fine-grained, with *Contents: Read-only* on `DirendAI/tarn`.
  It is used only to build the image and isn't stored in it.

## Deploy

Open [Cloud Shell](https://shell.cloud.google.com), which already has Docker
and `gcloud`, and run:

```bash
gcloud config set project <your project ID>
read -rs GITHUB_TOKEN && export GITHUB_TOKEN      # paste the token, then press Enter

git clone https://github.com/DirendAI/tarn-revenue-demo.git && cd tarn-revenue-demo
REGION=europe-west1
IMAGE=$REGION-docker.pkg.dev/$(gcloud config get-value project)/demo/revenue-mcp

gcloud services enable run.googleapis.com artifactregistry.googleapis.com
gcloud artifacts repositories create demo --repository-format=docker --location=$REGION
gcloud auth configure-docker $REGION-docker.pkg.dev --quiet

docker build --secret id=github_token,env=GITHUB_TOKEN -t $IMAGE .
docker push $IMAGE

gcloud run deploy revenue-mcp --image $IMAGE --region $REGION \
  --no-invoker-iam-check --port 8000 --cpu 1 --memory 512Mi \
  --min-instances 0 --max-instances 1 --timeout 30 \
  --set-env-vars TARN_MCP_RATE_LIMIT=600,TARN_MCP_QUERY_TIMEOUT_S=10
```

The last command prints the service URL. The MCP address is that URL plus `/mcp`.

## Check it

Add the MCP address to Claude as a custom connector, without authentication,
and ask:

> Our data ends on 30 November 2026. Why did recurring revenue drop last
> month, and which customers caused it?

The answer should say that MRR fell by €10,893, from €111,999 to €101,106.

## What it costs

Cloud Run bills only while a request is running, and its monthly free tier
covers about 50 hours of that. `--max-instances 1` limits the worst case:
one instance busy all month costs about $60. A
[budget alert](https://console.cloud.google.com/billing/budgets) tells you
early if that starts to happen.

## What visitors can do

List the semantic model and query its 8 metrics. There is no SQL tool, and
nothing can be written. Each IP address can make 600 requests a
minute. Keep that high: everyone who connects from claude.ai shares
[Anthropic's addresses](https://platform.claude.com/docs/en/api/ip-addresses).

## Later

- **Update:** `git pull`, then run the build, push and deploy commands again.
- **Take it offline:** `gcloud run services delete revenue-mcp --region europe-west1`
- **New numbers:** after running the pipeline again, copy
  `lake/gold/fct_mrr_monthly/data.parquet` into `gold/fct_mrr_monthly/`.
