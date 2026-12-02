# AWS re:Invent 2026 day 2: ten explainers (2 December 2026)

Ten articles in `content/news/`, one per item of the "What's New on AWS: re:Invent 2026 day 2 recap" list, each
800 to 1,000 words with one draw.io figure. All are `status: review`; a push only creates drafts.

| Article (`content/news/…`) | Figure |
|---|---|
| `amazon-ergo-open-weight-model-bedrock` | `ergo-deployment-options` |
| `aws-greenlight-agent-guardrails-automated-reasoning` | `greenlight-enforcement` |
| `amazon-bedrock-gateway-smart-routing-cost-control` | `bedrock-gateway-smart-routing` |
| `aws-iam-agent-workload-identity-spiffe` | `iam-agent-workload-identity` |
| `cloudwatch-omni-agent-experiments-slos` | `cloudwatch-omni-agent-release-loop` |
| `aws-assurance-ai-compliance-audit-readiness` | `aws-assurance-evidence-flow` |
| `aws-continuum-software-supply-chain-agents` | `continuum-supply-chain-agents` |
| `amazon-ec2-p7-verarubin-ultraservers` | `ec2-p7-verarubin-ultraserver` |
| `amazon-ec2-x9g-x9gd-graviton5` | `ec2-x9g-graviton5-family` |
| `aws-amplify-gen3-web-apps-live-url` | `amplify-code-to-live-url` |

## Sources of truth

Read on 2 December 2026: the AWS News Blog post "AWS builds for more ambitious agents", the AWS What's New posts
for IAM agent and workload identity, CloudWatch Omni, AWS Assurance, Continuum (software supply chain, agents),
EC2 P7 and Amplify, the EC2 X9g product page, the Hugging Face model card for Ergo, and the press and community
write-ups listed in each article's `sources`. Nothing was tested hands-on; every article says so in its first line.

The AWS What's New post for Greenlight could not be opened while writing, so that article rests on the AWS News
Blog post and press coverage.

## Figures

```bash
python3 docs/knowledge-sharing/reinvent-2026-day2/diagrams/build_diagrams.py   # writes the .drawio files
bash docs/knowledge-sharing/reinvent-2026-day2/diagrams/export.sh              # draw.io CLI → public/images/reinvent-2026-day2/
```

`drawio_model.py` is a copy of the valkey-minikube one. Do not use `map` or `find` as cell ids: draw.io's export
fails on them. After editing a `.drawio` file by hand, run only `export.sh`.

## Recheck before publishing

- Preview status, Regions and prices: Greenlight, Bedrock Gateway, smart routing, IAM agent identity, Continuum and
  X9gdz were previews on 1 December 2026, and several had no published price.
- Figures taken from write-ups and not from AWS pages: Assurance pricing ($0.10 per APU, $0.05 per GB-month),
  the 12 Regions of CloudWatch Omni, the EKS Region exclusions and Private CA billing for IAM identities, X9g launch
  Regions, Ergo's expert counts and licence conditions, and Amplify's local stack, canary deploys and idle sleep.
- Ergo benchmark and speed claims are Amazon's own; add independent results when they exist.
