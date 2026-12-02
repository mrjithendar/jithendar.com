#!/usr/bin/env python3
"""Figures for the ten AWS re:Invent 2026 day 2 articles (content/news/reinvent-2026-*.mdx).

    python3 docs/knowledge-sharing/reinvent-2026-day2/diagrams/build_diagrams.py
    bash docs/knowledge-sharing/reinvent-2026-day2/diagrams/export.sh

The first command writes one editable .drawio file per figure beside this script; the second has the draw.io desktop
CLI export each to public/images/reinvent-2026-day2/<name>.svg and .png. After editing a .drawio file by hand, run
only export.sh, or this script overwrites the edits.

Every label comes from AWS's announcements of 30 November and 1 December 2026 (see the README beside this folder).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawio_model import Diagram  # noqa: E402

HERE = Path(__file__).resolve().parent
R, L, T, B = (1, 0.5), (0, 0.5), (0.5, 0), (0.5, 1)


def ergo():
    d = Diagram("ergo-deployment-options", 960, 470, "Amazon Ergo: one set of weights, three ways to run it")
    d.node("app", "client", 20, 150, 190, 76, "Coding agent or app", "long, multi-step tasks", "tool calls, large repos")
    d.zone("z-bedrock", "Amazon Bedrock (managed, zero data retention)", 250, 48, 420, 200, "cluster")
    d.node("std", "ai", 270, 80, 380, 66, "Ergo, standard mode", "400+ output tokens/s on Trainium3",
           "$1 input, $3 output per 1M tokens")
    d.node("turbo", "optional", 270, 162, 380, 66, "Ergo, turbo mode (limited preview)",
           "up to 2,200 output tokens/s", "Trainium3 + Trainium3SR, price not announced")
    d.node("model", "ai", 710, 80, 230, 148, "Ergo-1.0", "mixture of experts", "1.1T parameters", "55B active per token",
           "256 experts, 8 per token", "1M context, 128K output")
    d.zone("z-own", "Outside Bedrock: you download the weights", 250, 270, 690, 124)
    d.node("hf", "external", 270, 302, 200, 72, "Hugging Face", "Amazon-FMR/Ergo", "MXFP4 (626 GB), MXFP8, BF16")
    d.node("self", "compute", 500, 302, 200, 72, "Your own hardware", "GPUs you run yourself", "custom Ergo licence applies")
    d.node("sm", "compute", 730, 302, 190, 72, "Amazon SageMaker AI", "customise the model", "with your own data")
    d.edge("app", "std", exit=(1, 0.3), entry=L)
    d.edge("app", "turbo", exit=(1, 0.7), entry=L)
    d.edge("std", "model", exit=R, entry=(0, 0.22), kind="control", arrow=False)
    d.edge("turbo", "model", exit=R, entry=(0, 0.78), kind="control", arrow=False)
    d.edge("hf", "self", exit=R, entry=L, kind="batch")
    d.edge("self", "sm", exit=R, entry=L, kind="batch", arrow=False)
    d.text("note", 20, 404, 920, 18, "Speed and price figures are Amazon's own, published on 1 December 2026. Turbo mode is a "
           "limited preview. The weights use a custom licence, not Apache 2.0 or MIT.", size=11)
    d.legend(432, labels={"ai": "The model on Bedrock", "optional": "Preview", "compute": "Where you can run it",
                          "external": "Weight download"})
    return d


def greenlight():
    d = Diagram("greenlight-enforcement", 960, 560, "AWS Greenlight (preview): rules are checked outside the agent")
    d.zone("z-design", "1. Define: turn written policy into rules a machine can prove things about", 20, 48, 920, 150)
    d.node("docs", "client", 40, 84, 190, 86, "Policies, procedures", "refund limits, approvals,", "past agent action records")
    d.node("xlate", "security", 270, 84, 200, 86, "Greenlight translates", "plain language becomes", "deterministic formal rules")
    d.node("analyse", "security", 510, 84, 200, 86, "Automated reasoning", "finds gaps and conflicts,", "risky access combinations")
    d.node("approve", "client", 750, 84, 170, 86, "A person approves", "nothing is enforced", "before this step")
    d.edge("docs", "xlate", exit=R, entry=L)
    d.edge("xlate", "analyse", exit=R, entry=L)
    d.edge("analyse", "approve", exit=R, entry=L, kind="control")
    d.zone("z-run", "2. Enforce: every action is checked before it happens", 20, 220, 920, 230, "cluster")
    d.node("agent", "ai", 40, 290, 170, 86, "AI agent", "has its own identity", "(AWS IAM for agents)")
    d.node("check", "security", 330, 270, 240, 126, "Greenlight check", "runs outside the agent", "agent cannot read or edit rules",
           "verdict is deterministic", "same input, same answer")
    d.node("tool", "service", 690, 256, 230, 66, "Action runs", "refund API, booking system")
    d.node("deny", "external", 690, 346, 230, 66, "Action blocked", "logged with the blocking rule")
    d.edge("agent", "check", label="proposed action", exit=R, entry=L)
    d.edge("check", "tool", label="within rules", exit=(1, 0.25), entry=L)
    d.edge("check", "deny", label="breaks a rule", exit=(1, 0.75), entry=L, kind="async")
    d.edge("approve", "check", exit=(0.2, 1), entry=(0.85, 0), kind="control", via=[(784, 232), (534, 232)])
    d.edge("deny", "docs", kind="batch", exit=B, entry=L, via=[(805, 432), (10, 432), (10, 127)], label="new action records suggest rule updates", t=-0.2)
    d.text("note", 20, 462, 920, 34, "Example from AWS: a customer-service agent may issue refunds only up to an approved limit and only "
           "after the required checks. If the model reasons wrongly, the check still holds, because it does not depend on the model.", size=11)
    d.legend(506, labels={"security": "Greenlight", "client": "People and policy", "service": "Business systems",
                          "external": "Refused action", "ai": "Agent"})
    return d


def gateway():
    d = Diagram("bedrock-gateway-smart-routing", 960, 510, "Amazon Bedrock Gateway and smart routing (gated preview)")
    d.node("users", "client", 20, 70, 180, 66, "People", "chat and IDE assistants")
    d.node("apps", "service", 20, 156, 180, 66, "Applications", "one endpoint, all models")
    d.node("agents", "ai", 20, 242, 180, 66, "Agents", "cost per agent session")
    d.zone("z-gw", "Amazon Bedrock Gateway (managed, shared across accounts)", 240, 48, 440, 300, "cluster")
    d.node("auth", "security", 260, 82, 400, 52, "1. Who is calling?", "AWS IAM, Okta or Microsoft Entra ID")
    d.node("access", "security", 260, 148, 400, 52, "2. May they use this model?", "model access per user, group or role")
    d.node("budget", "security", 260, 214, 400, 52, "3. Is there budget left?", "dollar limit; stops before the model is called")
    d.node("route", "ai", 260, 280, 400, 52, "4. Smart routing (optional)", "picks a model in the family by task difficulty")
    d.node("small", "ai", 720, 70, 220, 70, "Smaller model", "routine summaries, lookups")
    d.node("large", "ai", 720, 164, 220, 70, "Most capable model", "hard reasoning, long tasks")
    d.node("ext", "external", 720, 258, 220, 70, "Other providers", "and models you host yourself")
    d.node("stop", "external", 20, 372, 180, 56, "Over budget", "refused, admin told")
    d.edge("users", "auth", exit=R, entry=L)
    d.edge("apps", "access", exit=R, entry=L)
    d.edge("agents", "budget", exit=R, entry=L, via=[(215, 275), (215, 240)])
    d.edge("auth", "access", exit=B, entry=T)
    d.edge("access", "budget", exit=B, entry=T)
    d.edge("budget", "route", exit=B, entry=T)
    d.edge("route", "small", exit=(1, 0.3), entry=L, via=[(700, 296), (700, 105)])
    d.edge("route", "large", exit=(1, 0.5), entry=L, via=[(700, 306), (700, 199)])
    d.edge("route", "ext", exit=(1, 0.7), entry=L, via=[(700, 316), (700, 293)])
    d.edge("budget", "stop", exit=(0, 0.8), entry=R, kind="async", via=[(228, 256), (228, 400)])
    d.node("obs", "ops", 240, 372, 440, 56, "Cost and audit trail", "CloudWatch, OpenTelemetry, CloudTrail (limit changes)")
    d.edge("route", "obs", exit=B, entry=T, kind="control")
    d.text("note", 20, 442, 920, 48, "Spend is broken down by model, provider, token type and identity. Smart routing works inside one "
           "model family (Anthropic or OpenAI in the preview) and has a shadow mode: it shows what it would have picked on live "
           "traffic without changing any response. AWS reports up to 50% lower cost at comparable quality in early results.", size=11)
    d.legend(500, labels={"security": "Identity, access, budget", "ai": "Models and routing", "ops": "Observability",
                          "external": "Outside Bedrock or refused", "service": "Applications", "client": "People"})
    return d


def iam():
    d = Diagram("iam-agent-workload-identity", 960, 460, "AWS IAM agent and workload identity (preview)")
    d.zone("z-run", "Where the workload runs", 20, 48, 250, 310)
    d.node("eks", "compute", 40, 80, 210, 76, "Amazon EKS pod", "via EKS Pod Identity", "EKS verifies the pod first")
    d.node("acr", "compute", 40, 172, 210, 76, "AgentCore Runtime", "agents built on Bedrock", "AgentCore")
    d.node("acg", "compute", 40, 264, 210, 76, "AgentCore Gateway", "tools and MCP servers", "behind one entry point")
    d.zone("z-iam", "AWS IAM (one-time setup per account)", 310, 48, 300, 310, "cluster")
    d.node("attest", "security", 330, 80, 260, 76, "1. Attestation", "the platform proves what", "the workload really is")
    d.node("issue", "security", 330, 172, 260, 76, "2. Identity issued", "SPIFFE-compliant name", "you choose (per agent)")
    d.node("cred", "security", 330, 264, 260, 76, "3. Short-lived credentials", "JWT and X.509 certificate", "renewed automatically")
    d.edge("eks", "attest", exit=(1, 0.25), entry=(0, 0.25))
    d.edge("acr", "attest", exit=R, entry=L, via=[(286, 210), (286, 118)])
    d.edge("acg", "attest", exit=R, entry=(0, 0.75), via=[(298, 302), (298, 137)])
    d.edge("attest", "issue", exit=B, entry=T)
    d.edge("issue", "cred", exit=B, entry=T)
    d.node("aws", "service", 660, 64, 280, 80, "AWS services", "IAM role: what it may do", "identity: which agent did it",
           "policies can name the identity")
    d.node("own", "service", 660, 160, 280, 60, "Your own APIs", "verify the JWT or mTLS certificate")
    d.node("third", "external", 660, 236, 280, 60, "Third-party services", "IAM Credential Broker (preview)")
    d.node("trail", "ops", 660, 312, 280, 60, "AWS CloudTrail", "each request traced to one agent")
    d.edge("cred", "aws", exit=(1, 0.2), entry=L, via=[(630, 279), (630, 104)])
    d.edge("cred", "own", exit=(1, 0.4), entry=L, via=[(638, 294), (638, 190)])
    d.edge("cred", "third", exit=(1, 0.6), entry=L, via=[(646, 310), (646, 266)])
    d.edge("aws", "trail", exit=(1, 0.5), entry=(1, 0.5), kind="control", via=[(950, 104), (950, 342)])
    d.text("note", 20, 384, 920, 48, "Before: ten agents sharing one IAM role look like one caller in the logs. After: the role still "
           "decides permissions, and the identity stays with the workload whichever role it uses. Available in all commercial "
           "Regions for IAM; the EKS part excludes Bahrain and UAE. X.509 certificates are billed through AWS Private CA.", size=11)
    d.legend(444, labels={"security": "IAM for agents", "compute": "Supported runtimes", "service": "What the identity opens",
                          "ops": "Audit", "external": "Outside AWS"})
    return d


def omni():
    d = Diagram("cloudwatch-omni-agent-release-loop", 960, 560, "Amazon CloudWatch Omni: gate the release, then watch cost and SLOs")
    d.zone("z-ci", "Before release: agent experiments in CI", 20, 48, 920, 170)
    d.node("ver", "service", 40, 96, 180, 76, "New agent version", "prompt, model or tool", "change in a pull request")
    d.node("exp", "ops", 260, 80, 240, 108, "Experiment run", "your dataset of test cases", "your evaluators score each one",
           "one command in the pipeline", "AgentCore Runtime or any HTTPS")
    d.node("verdict", "security", 540, 96, 180, 76, "Verdict", "pass or fail", "fail on a regression")
    d.node("release", "compute", 760, 96, 160, 76, "Release", "only when the", "verdict is pass")
    d.edge("ver", "exp", exit=R, entry=L)
    d.edge("exp", "verdict", exit=R, entry=L)
    d.edge("verdict", "release", exit=R, entry=L)
    d.zone("z-prod", "After release: production in CloudWatch Omni", 20, 240, 920, 214, "cluster", corner="right")
    d.node("agent", "ai", 40, 300, 180, 90, "Agent in production", "traces and metrics", "OpenTelemetry", "any cloud or runtime")
    d.node("cost", "ops", 260, 276, 240, 66, "Agent cost (preview)", "per agent, model, session or tag", "alert at a spend threshold")
    d.node("slo", "ops", 260, 360, 240, 66, "Service Level Objectives", "availability and latency goals", "error budget and burn rate")
    d.node("alert", "messaging", 540, 318, 180, 66, "Alert", "burn rate too high", "or budget nearly spent")
    d.node("inv", "ai", 760, 304, 160, 94, "Investigation", "AWS DevOps Agent", "or a partner agent", "starts automatically")
    d.edge("release", "agent", exit=B, entry=T, kind="control", via=[(840, 228), (130, 228)])
    d.edge("agent", "cost", exit=(1, 0.3), entry=L)
    d.edge("agent", "slo", exit=(1, 0.7), entry=L)
    d.edge("cost", "alert", exit=R, entry=(0, 0.3), kind="async")
    d.edge("slo", "alert", exit=R, entry=(0, 0.7), kind="async")
    d.edge("alert", "inv", exit=R, entry=L, kind="async")
    d.edge("inv", "ver", exit=B, entry=B, kind="batch", via=[(840, 440), (10, 440), (10, 200), (130, 200)],
           label="failures become new test cases", t=-0.3)
    d.text("note", 20, 466, 920, 32, "Announced on 1 December 2026. Experiments and SLOs are available wherever CloudWatch Omni is; "
           "agent cost is a preview and covers Amazon Bedrock model calls wherever the agent itself runs.", size=11)
    d.legend(508, labels={"ops": "CloudWatch Omni", "security": "Release gate", "ai": "Agents", "messaging": "Alerts",
                          "service": "Your change", "compute": "Deployment"})
    return d


def assurance():
    d = Diagram("aws-assurance-evidence-flow", 960, 450, "AWS Assurance: continuous evidence instead of audit season")
    d.zone("z-org", "AWS Organizations accounts", 20, 48, 230, 310)
    d.node("res", "compute", 36, 82, 198, 76, "600+ resource types", "compute, storage, IAM,", "networking and more")
    d.node("agents", "ai", 36, 174, 198, 76, "AI agents", "built on Amazon Bedrock", "AgentCore")
    d.node("docs", "client", 36, 266, 198, 76, "Uploaded documents", "policies, training records", "(non-technical controls)")
    d.zone("z-as", "AWS Assurance", 290, 48, 380, 310, "cluster")
    d.node("disc", "ops", 310, 82, 340, 56, "Continuous discovery", "a resource change triggers a new assessment")
    d.node("ev", "data", 310, 152, 340, 56, "Evidence store", "collected automatically; documents linked once")
    d.node("controls", "security", 310, 222, 340, 56, "Mapped to 4,000+ controls", "15+ frameworks, or your own custom one")
    d.node("findings", "security", 310, 292, 340, 56, "Ranked findings", "resource, account, Region and a suggested fix")
    d.edge("res", "disc", exit=R, entry=(0, 0.3))
    d.edge("agents", "disc", exit=R, entry=(0, 0.7), via=[(270, 212), (270, 121)])
    d.edge("docs", "ev", exit=R, entry=L, via=[(280, 304), (280, 180)], kind="batch")
    d.edge("disc", "ev", exit=B, entry=T)
    d.edge("ev", "controls", exit=B, entry=T)
    d.edge("controls", "findings", exit=B, entry=T)
    d.node("fw", "external", 710, 82, 230, 92, "Frameworks", "SOC 2, PCI DSS,", "NIST 800-53, FedRAMP,", "custom frameworks")
    d.node("grc", "client", 710, 194, 230, 66, "GRC team and auditors", "audit readiness, any day")
    d.node("mcp", "ai", 710, 280, 230, 78, "MCP server", "assistants and agents query", "findings and evidence")
    d.edge("fw", "controls", exit=L, entry=(1, 0.3), kind="control", via=[(690, 128), (690, 239)])
    d.edge("findings", "grc", exit=(1, 0.3), entry=L, via=[(698, 309), (698, 227)])
    d.edge("findings", "mcp", exit=(1, 0.7), entry=L)
    d.text("note", 20, 376, 920, 48, "Generally available since 1 December 2026 in N. Virginia, Oregon, Sydney, Tokyo and Ireland, "
           "with a 60-day trial. Assurance reports readiness; it does not make a workload compliant, and an auditor still "
           "signs the report. Cost scales with controls, assessment frequency and resource count, so pilot one framework first.", size=11)
    d.legend(438, labels={"security": "Controls and findings", "ops": "Discovery", "data": "Evidence", "compute": "AWS resources",
                          "client": "People and documents", "ai": "Agents and MCP", "external": "Frameworks"})
    return d


def continuum():
    d = Diagram("continuum-supply-chain-agents", 960, 600, "AWS Continuum: supply chain (preview) and agents (gated preview)")
    d.zone("z-sc", "Continuum for software supply chain: check before install", 20, 48, 920, 250, "cluster")
    d.node("dev", "client", 40, 84, 190, 56, "Developer workstation", "npm install, pip install")
    d.node("ci", "ops", 40, 154, 190, 56, "Build pipeline", "CI/CD dependency step")
    d.node("coder", "ai", 40, 224, 190, 56, "AI coding agent", "adds packages, MCP servers")
    d.node("check", "security", 290, 112, 250, 110, "Continuum blocking", "checks each package and", "MCP server before install",
           "behavioural detection engine", "keeps the block list current")
    d.node("ok", "service", 600, 84, 320, 56, "Allowed", "the install continues from the registry")
    d.node("bad", "external", 600, 154, 320, 56, "Blocked", "malicious package never reaches the build")
    d.node("img", "optional", 600, 224, 320, 56, "Runtime images (gated preview)", "Python, Node.js, Java, Go on AL2027")
    for s, fy in (("dev", 0.2), ("ci", 0.5), ("coder", 0.8)):
        d.edge(s, "check", exit=R, entry=(0, fy))
    d.edge("check", "ok", exit=(1, 0.25), entry=L)
    d.edge("check", "bad", exit=(1, 0.6), entry=L, kind="async")
    d.zone("z-ag", "Continuum for agents: find what is already running", 20, 320, 920, 170)
    d.node("clouds", "compute", 40, 362, 250, 96, "AWS, Azure, Google Cloud", "containers and serverless", "functions that hide agents",
           "no tags or code changes")
    d.node("inv", "security", 350, 362, 250, 96, "Agent inventory", "identity, permissions,", "models and tools, each", "with supporting evidence")
    d.node("flag", "external", 660, 352, 260, 52, "Flag", "access beyond the agent's job")
    d.node("reg", "ops", 660, 418, 260, 52, "AWS Agent Registry", "EKS agents published; owners claim")
    d.edge("clouds", "inv", exit=R, entry=L, kind="control")
    d.edge("inv", "flag", exit=(1, 0.3), entry=L, kind="async")
    d.edge("inv", "reg", exit=(1, 0.75), entry=L)
    d.text("note", 20, 502, 920, 32, "Blocking is a public preview in N. Virginia, Oregon and Frankfurt, priced per package evaluation. "
           "Amazon Inspector is credited on more than 195,000 reports in the OpenSSF Malicious Packages database, over 80% of it.", size=11)
    d.legend(544, labels={"security": "AWS Continuum", "client": "Developers", "ops": "Pipelines and registry", "ai": "Coding agents",
                          "service": "Clean dependency", "external": "Blocked or flagged", "optional": "Gated preview", "compute": "Clouds scanned"})
    return d


def p7():
    d = Diagram("ec2-p7-verarubin-ultraserver", 960, 470, "Amazon EC2 P7: one UltraServer, an UltraCluster, and the 8-GPU instance")
    d.zone("z-us", "P7-VeraRubin UltraServer (NVIDIA Vera Rubin NVL72)", 20, 48, 440, 250, "cluster")
    d.node("gpus", "compute", 40, 84, 400, 80, "72 NVIDIA Rubin GPUs", "one NVLink domain: the GPUs behave as one pool",
           "2.3x GPU compute, 2.4x GPU memory bandwidth", "(compared with P6e-GB300 UltraServers)")
    d.node("nitro", "security", 40, 180, 190, 96, "AWS Nitro System", "no operator access", "encryption by default", "live updates")
    d.node("efa", "network", 250, 180, 190, 96, "EFAv5", "scale-out networking", "up to 115.2 Tbps", "per UltraServer")
    d.edge("gpus", "efa", exit=(0.78, 1), entry=T)
    d.zone("z-uc", "EC2 UltraCluster: many UltraServers", 500, 48, 440, 250)
    for i, x in enumerate((520, 660, 800)):
        d.node(f"u{i}", "compute", x, 96, 120, 60, "UltraServer", "72 GPUs")
    d.node("fabric", "network", 520, 196, 400, 76, "EFAv5 fabric", "encrypted traffic between UltraServers",
           "pretraining and serving frontier models")
    for i in range(3):
        d.edge(f"u{i}", "fabric", exit=B, entry=((60 + 140 * i) / 400, 0), both=True)
    d.edge("efa", "fabric", exit=R, entry=L, both=True, via=[(470, 228), (470, 234)])
    d.node("inst", "compute", 20, 320, 440, 80, "P7-Rubin instance", "8 NVIDIA Rubin GPUs in one instance",
           "2.6x GPU compute, 2x memory bandwidth vs P6-B300", "inference up to about 1T parameters, RL post-training")
    d.node("buy", "ops", 500, 320, 210, 80, "How you buy it", "EC2 Capacity Blocks for ML", "reserve a window", "ahead of time")
    d.node("where", "external", 730, 320, 210, 80, "Where", "UltraServers: N. Virginia", "Instances: Oregon", "also AWS AI Factories")
    d.text("note", 20, 414, 920, 34, "All multipliers are vendor-reported comparisons with the previous generation. AWS published no "
           "per-GPU memory, CPU counts, cooling details or prices in the announcement, so size the workload from your own benchmarks.", size=11)
    d.legend(460, labels={"compute": "GPU capacity", "network": "Networking", "security": "Nitro isolation", "ops": "Purchasing",
                          "external": "Regions at launch"})
    return d


def x9g():
    d = Diagram("ec2-x9g-graviton5-family", 960, 460, "Graviton5 memory-optimised family: X9g, X9gd and X9gdz")
    d.node("chip", "compute", 20, 56, 920, 72, "AWS Graviton5 (Arm Neoverse V3 cores)",
           "up to 25% more compute than Graviton4 X8g, 5x larger L3 cache, DDR5 at 8800 MT/s",
           "always-on memory encryption, Nitro Isolation Engine (formally verified isolation)")
    d.node("x9g", "compute", 20, 160, 290, 126, "X9g (generally available)", "EBS-only storage", "1 to 192 vCPU, 1:16 ratio",
           "16 GiB to 3 TiB memory", "up to 100 Gbps network", "up to 72 Gbps EBS")
    d.node("x9gd", "data", 335, 160, 290, 126, "X9gd (generally available)", "same sizes as X9g, plus", "local NVMe SSD",
           "59 GB up to 3 x 3,800 GB", "(11.4 TB) on the largest", "sizes and metal")
    d.node("x9gdz", "optional", 650, 160, 290, 126, "X9gdz (preview)", "high-frequency Graviton5", "up to 96 vCPU, 1.5 TiB",
           "11.4 TB local NVMe", "for single-thread speed:", "EDA, databases, simulation")
    for n, fx in (("x9g", 145 / 920), ("x9gd", 0.5), ("x9gdz", 775 / 920)):
        d.edge("chip", n, exit=(fx, 1), entry=T, kind="control")
    d.node("w1", "service", 20, 320, 215, 66, "In-memory databases", "Redis or Valkey, SAP HANA,", "large caches")
    d.node("w2", "service", 255, 320, 215, 66, "Vector databases", "big indexes kept in RAM", "for RAG retrieval")
    d.node("w3", "service", 490, 320, 215, 66, "Relational databases", "large buffer pools,", "real-time analytics")
    d.node("w4", "service", 725, 320, 215, 66, "EDA and simulation", "chip design, physical", "implementation runs")
    d.edge("x9g", "w1", exit=(0.4, 1), entry=T)
    d.edge("x9g", "w2", exit=(0.8, 1), entry=(0.2, 0), via=[(252, 302), (298, 302)])
    d.edge("x9gd", "w2", exit=(0.2, 1), entry=(0.7, 0), via=[(393, 302), (405.5, 302)])
    d.edge("x9gd", "w3", exit=(0.8, 1), entry=(0.3, 0), via=[(567, 302), (554.5, 302)])
    d.edge("x9gdz", "w3", exit=(0.1, 1), entry=(0.85, 0), via=[(679, 302), (672.75, 302)])
    d.edge("x9gdz", "w4", exit=(0.6, 1), entry=T, via=[(824, 302), (832.5, 302)])
    d.text("note", 20, 400, 920, 34, "X9g and X9gd launched on 1 December 2026 in US East (N. Virginia) and US West (Oregon). Choose "
           "X9gd when the working set spills to fast local disk; local NVMe data is lost when the instance stops, so replicate it.", size=11)
    d.legend(446, labels={"compute": "Graviton5 and EBS-only", "data": "With local NVMe", "optional": "Preview", "service": "Typical workloads"})
    return d


def amplify():
    d = Diagram("amplify-code-to-live-url", 960, 470, "The new AWS Amplify: from code to a live URL")
    d.node("dev", "client", 20, 84, 190, 66, "Developer", "Amplify CLI or console")
    d.node("coder", "ai", 20, 170, 190, 80, "AI coding agent", "Kiro, Claude Code, Codex,", "Cursor + Agent Toolkit")
    d.node("repo", "service", 20, 270, 190, 66, "Your app", "Next.js, SvelteKit, Astro")
    d.zone("z-deploy", "One deploy: frontend and backend", 250, 48, 300, 300, "cluster")
    d.node("build", "ops", 270, 84, 260, 56, "1. Build", "framework detected, SSR supported")
    d.node("mig", "ops", 270, 156, 260, 56, "2. Database changes", "applied before the new version")
    d.node("live", "ops", 270, 228, 260, 56, "3. Go live", "new version receives traffic")
    d.node("back", "optional", 270, 300, 260, 36, "Roll back: same commands")
    d.edge("dev", "build", exit=R, entry=(0, 0.3))
    d.edge("coder", "build", exit=R, entry=(0, 0.7), via=[(230, 210), (230, 123)])
    d.edge("repo", "coder", exit=T, entry=B, kind="control", arrow=False)
    d.edge("build", "mig", exit=B, entry=T)
    d.edge("mig", "live", exit=B, entry=T)
    d.zone("z-svc", "What one Amplify plan includes", 590, 48, 350, 300)
    d.node("host", "network", 610, 84, 310, 52, "Hosting", "live URL in under a minute, autoscaling")
    d.node("pg", "data", 610, 148, 310, 52, "Managed PostgreSQL", "one database per preview environment")
    d.node("auth", "security", 610, 212, 310, 52, "Authentication", "sign-in, including social accounts")
    d.node("api", "service", 610, 276, 310, 52, "Data API", "generated from the database schema")
    d.edge("live", "host", exit=R, entry=L, via=[(570, 256), (570, 110)])
    d.edge("mig", "pg", exit=(1, 18 / 56), entry=L)
    d.node("user", "client", 610, 372, 150, 56, "Visitors", "open the live URL")
    d.node("aws", "external", 780, 372, 160, 56, "AWS services", "S3, Amazon Bedrock")
    d.edge("user", "host", exit=T, entry=(0, 0.85), via=[(685, 360), (600, 360), (600, 128)])
    d.edge("api", "aws", exit=(0.8, 1), entry=T)
    d.text("note", 20, 380, 560, 62, "Launched on 30 November 2026 in nine Regions, including Mumbai. One monthly plan covers hosting, "
           "database and sign-in with no per-seat fee; the Basic plan is free to start (up to 25 apps and 2 backends). "
           "Existing Amplify apps keep deploying unchanged.", size=11)
    d.legend(452, labels={"ops": "Deploy steps", "network": "Hosting", "data": "Database", "security": "Sign-in",
                          "service": "App and API", "ai": "Coding agents", "client": "People", "external": "Other services",
                          "optional": "Rollback"})
    return d


FIGURES = [ergo, greenlight, gateway, iam, omni, assurance, continuum, p7, x9g, amplify]


def main():
    names = []
    for make in FIGURES:
        d = make()
        (HERE / f"{d.name}.drawio").write_text(d.xml(), encoding="utf-8")
        names.append(d.name)
    (HERE / "figures.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
    print(f"{len(names)} .drawio files: {', '.join(names)}")


if __name__ == "__main__":
    main()
