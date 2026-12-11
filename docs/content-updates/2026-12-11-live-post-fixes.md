# Changes to existing posts, 11 December 2026

Edited copies are in `improvements/content/blog/` and `improvements/content/projects/`; nothing in the jithendar.com repository was touched. Slugs and statuses are unchanged in every file. Published posts are not updated by a repo push: paste each change below in **Admin → Posts**. The per-file section at the end gives every new title, seoTitle, description, seoDescription and related list verbatim, and every body change as a diff (the `+` lines are the exact new text).

The validator (`tools/validate.py`) passes on 38 of the 40 changed files. The two ERRs are em-dashes that were already there in old text I didn't touch: two table cells in `roboshop-ai-microservices-architecture` and an external source title in `top-100-ai-startups-india-2026`. No new text has an em-dash.

## Files changed per fix

| Fix | Files | Posts |
|---|---|---|
| 1 shell vs pandas/pytest | 1 | /blog/shell-scripting-vs-python |
| 2 "typescript vs python" | 2 | /blog/python-vs-typescript, /blog/python-vs-go-vs-typescript (the owner page, /blog/typescript-advantages-over-python-and-go, is unchanged) |
| 3 RoboShop overview | 1 | /projects/roboshop-ai |
| 4 Contabo update callouts | 8 | argocd-gitops-deploy-k3s-app-of-apps, argocd-k3s-hetzner-terraform-helm, istio-service-mesh-minikube-features-setup-troubleshooting, valkey-redis-sentinel-minikube-terraform, cloudnativepg-postgres-cluster-minikube-terraform, logging-tracing-observability-jithendar-com, moks-observability-logging-tracing-ai-agent-monitoring, github-actions-runners-k3s-arc-terraform |
| 5 minikube addresses | 0 | list below |
| 6 what replaced it | 3 | traefik-minikube-architecture-implementation, lancedb-cloudflare-r2-seo-agent-admin-browser, bge-m3-ollama-pgvector-moks-sre-retire-opensearch |
| 7 moks-tech links | 5 | argocd-gitops-deploy-k3s-app-of-apps, argocd-k3s-hetzner-terraform-helm, dependabot-setup-five-repositories, ansible-explained-roboshop-repository, cloudflare-turnstile-nextjs-bot-protection |
| 8 archived repos | 2 | pytorch-onnx-reranker-seo-agent-ask-the-blog, rag-eval-yaml-question-set-ask-the-blog |
| 9 Let's Encrypt refresh | 1 | lets-encrypt-k3s-cert-manager-automatic-renewal |
| 10 Dependabot count | 1 | dependabot-setup-five-repositories |
| 11 CI numbers | 1 | moks-sre-github-actions-ci-cd-pipeline |
| 12 embedding table | 1 | switch-embedding-model-bge-m3-seo-agent-jithendar-com |
| 13 seoTitle <= 60 | 10 | deceptive-pages, k3s-restart-loop, keda, kubernetes-node-out-of-memory, public-grafana, pytorch-onnx, rag-eval-yaml, lancedb, moks-sre-github-actions, switch-embedding |
| 14 seoDescription | 9 | deploy-roboshop-ai-amazon-eks, four-ai-systems-one-cluster, langchain-vs-langgraph-sre-agent-moks, roboshop-ai-eks-system-design, roboshop-ai-microservices-architecture, roboshop-ai-microservices, top-100-ai-startups-india-2026, plus /projects/roboshop-ai and /projects/nextjs-site-on-kubernetes |
| 15 related posts | 10 | cloudflare-turnstile, learning-typescript, top-100-ai-startups-india-2026, github-actions-authenticate-minikube, kubernetes-history, langchain-vs-langgraph, learning-terraform, roboshop-ai-microservices-architecture, /projects/nextjs-site-on-kubernetes, /projects/roboshop-ai |

40 files in all (several carry more than one fix).

## Decisions and things I couldn't do

- **Fix 2, owner page.** As briefed, `/blog/typescript-advantages-over-python-and-go` owns "typescript vs python" (its seoTitle already reads "TypeScript vs Python and Go: When TypeScript Wins") and is unchanged. The other two now have titles for their own angle (side-by-side code; the three-way comparison) and a sentence linking to the owner.
- **Fix 2, canonical.** moks-cms supports `canonicalUrl` (src/lib/posts.ts), but docs/CONTENT_MODEL.md defines it for syndicated content, and a post with an external `canonicalUrl` is never put in the sitemaps. These three are different articles, not copies, so I didn't add it.
- **Fix 3.** The overview says RoboShop AI started from the open-source Robot Shop sample (Apache 2.0). That's based on `legacy/robot-shop-master.zip` in roboshop-ai-app's history and `services/web/frontend/images/README.md` ("Legacy Robot Shop image assets ... see LICENSE", an Apache 2.0 licence). Check that this sits well with the page's "proprietary, all rights reserved" paragraph. I also corrected "Images are published to Amazon ECR": the roboshop-ai-app README says ghcr.io.
- **Fix 4.** Where a post already had an "Update, 3 December 2026" callout, I folded it into the new "Update, December 2026" callout at the top instead of stacking two. Only sentences that state the current setup (for example "Argo CD runs on mk4") were put in the past; dated history and the "Where this stood" snapshots are unchanged. Tables that describe mk4 were left as they were: the callout covers them. I didn't say that mk4 is deleted or that Argo CD, MOKS or the runners run on Contabo, because nothing I read confirms it.
- **Fix 6, bge-m3 post.** The brief says the pgvector index was replaced by Qdrant. That's true for seo-agent's article index (moks-cms docs/seo/DECISIONS.md, D-119, 1 December 2026), not for MOKS: moks-sre-agent docs/SHARED_KNOWLEDGE.md says MOKS's own pgvector index "is unchanged and still searched first", with Qdrant's `sre_knowledge` as a second source. The callout says both. Kong: moks-cms D-62 has Kong only on a branch, and master routes through the Istio gateway, so the Traefik note says a Kong move is planned and not built.
- **Fix 7.** Only one link URL actually pointed at github.com/moks-tech (the `ansible-pull` command). Everywhere else the URL was already github.com/mrjithendar/... and only the visible link text said moks-tech or an old repo name, so I changed the text. Mentions of moks-tech in image alt text, code-block titles and the editorial Todo notes were left as they are. Repo URLs inside quoted YAML from committed files (`repoURL: https://github.com/mrjithendar/moks-sre.git` in the Argo CD posts) were left alone, because the files in the repos still say that. `aws-vpc-explained-guided-tour` mentions moks-tech/aws-vpc only in its Todo note, not in a link, so I left it. I couldn't check redirects on GitHub (its API is blocked from here).
- **Fix 8.** Neither the moks-seo-agent nor the newsroom README has an archived notice, and I couldn't read GitHub's archived flag. The moks-cms README and D-105 say moks-seo-agent moved back into moks-cms (`seo-agent/`) on 26 November 2026, so I used "(archived)" and pointed file links at moks-cms where the same file exists. None of the five posts links to the newsroom repo, and shared-hybrid-rag, switch-embedding and lancedb don't link to moks-seo-agent at all (they only name it in text or code labels), so only two files changed. Please confirm the repos really are archived on GitHub.
- **Fix 10.** 13 public repos: the 12 in /home/user/repos plus jithendar.com. 9 have `.github/dependabot.yml` (aws-infra, k8s-deployments, moks-cms, moks-rag, moks-seo-agent, moks-sre-agent, newsroom, practice-programming, roboshop-ai-app); ansible, aws-vpc, monitoring and jithendar.com don't. I couldn't reproduce 114: after fetching full history, commits authored by dependabot since 15 October 2026 in the git history of all the local repos number **151** (142 if commits with the same date and subject are counted once). Per repo: moks-sre-agent 52, moks-cms 48, k8s-deployments 14, roboshop-ai-app 10, moks-seo-agent 8, newsroom 8, aws-infra 4, practice-programming 4, ansible 2, moks-rag 1. So the post says [YOUR NUMBER].
- **Fix 11.** The 316 runs, 41% success and 9.6-minute median are in the post as given in my brief ("read from the GitHub Actions API on 11 December 2026"). I couldn't confirm them myself (the GitHub API is blocked from this session), and I added a second blank for which branches and dates the 316 runs cover, because the post's own numbers are 22 runs on master and the two aren't comparable without it.
- **Fix 12.** The benchmark is MOKS's, on 81 synthetic SRE documents and 85 questions, run on an arm64 Mac (macOS) on 20 November 2026, with every model in torch (sentence-transformers), not Ollama. The section says all three things, and that it isn't a test of Ask the Blog.
- **Fix 14.** No description or seoDescription in content/ is over 160 characters, so nothing needed trimming. Several seoDescriptions are 156 to 160 characters (over the brief's 155 but inside the CMS limit); I left them.
- **Fix 15.** "No related posts" isn't visible in the files (the audit scan was still running), so I picked the 10 pages whose related lists held no other blog post or only the retired Traefik post, or only one blog post: see the table above.

## Fix 5: posts with "minikube" in the address (no change; option)

No change now. If one of these is ever rewritten, give it a new address and add a 308 redirect from the old one in `config/redirects.json` (entries are `{ "source": "/blog/<old>", "destination": "/blog/<new>" }`).

- /blog/cloudnativepg-postgres-cluster-minikube-terraform
- /blog/github-actions-authenticate-minikube
- /blog/istio-service-mesh-minikube-features-setup-troubleshooting
- /blog/kiali-minikube-service-mesh-observability
- /blog/traefik-minikube-architecture-implementation
- /blog/valkey-redis-sentinel-minikube-terraform

(Related: /blog/kubernetes-node-out-of-memory-postmortem-mk4 has "mk4" in its address.)

## Posts with no featuredImage in the file (not changed; may already be set in the admin)

/blog/build-train-llm-jax-deeplearning-ai-course, /blog/cloudflare-turnstile-nextjs-bot-protection, /blog/cloudnativepg-postgres-cluster-minikube-terraform, /blog/dependabot-setup-five-repositories, /blog/deploy-roboshop-ai-amazon-eks, /blog/devops-interview-preparation-guide, /blog/fastapi-and-fastmcp-ai-projects, /blog/four-ai-systems-one-cluster, /blog/github-actions-authenticate-minikube, /blog/istio-service-mesh-minikube-features-setup-troubleshooting, /blog/kiali-minikube-service-mesh-observability, /blog/kubernetes-history-origins-evolution-milestones, /blog/langchain-vs-langgraph-sre-agent-moks, /blog/learning-terraform-real-project-tools-repository, /blog/learning-typescript-real-project-jithendar-com, /blog/llmops-mlops-a-practical-guide-for-ml-platform-engineers-tq8j, /blog/mermaid-diagrams-on-jithendar-com, /blog/moks-observability-logging-tracing-ai-agent-monitoring, /blog/moks-rag-and-skills-design, /blog/multi-ai-agent-systems-with-crewai-course-notes, /blog/opa-gatekeeper-kubernetes-policies-jithendar-com, /blog/python-tutorial-beginners-real-projects, /blog/python-vs-go-vs-typescript, /blog/python-vs-typescript, /blog/pytorch-rag-reranking-moks-sre-agent, /blog/roboshop-ai-architecture, /blog/roboshop-ai-eks-system-design, /blog/roboshop-ai-gateway, /blog/roboshop-ai-mcp-server, /blog/roboshop-ai-microservices, /blog/roboshop-ai-shopping-agent, /blog/shell-scripting-vs-python, /blog/ssg-isr-nextjs-jithendar-com, /blog/top-100-ai-startups-india-2026, /blog/typescript-advantages-over-python-and-go, /blog/valkey-redis-sentinel-minikube-terraform, /projects/moks, /projects/nextjs-site-on-kubernetes (36 posts, 2 projects).

## Every change, file by file

## /blog/shell-scripting-vs-python

File: `improvements/content/blog/shell-scripting-vs-python.mdx`  
Fix: 1  
What changed: New description, seoTitle and seoDescription that promise the pandas/pytest/pip comparison; new section "## Where pandas, pytest and pip fit" inserted after the "When to choose each" table (before "## Using both together"); five sources added (pandas, pytest x2, pip, Bats).
Front matter:

- **description**: was `Shell scripting vs Python, side by side: runnable Bash and Python examples for files, JSON, APIs, errors and DevOps automation, with real scripts from my repos.`  
  now: `Shell scripting vs Python, pandas and pytest: runnable Bash and Python examples for files, JSON, CSV, APIs, errors and tests, with real scripts from my repos.`
- **seoTitle**: was `Bash vs Python for DevOps Automation: When to Use Each`  
  now: `Shell Scripting vs Python, pandas, pytest: When to Use Each`
- **seoDescription**: was `Shell scripting vs Python, side by side: runnable Bash and Python examples for files, JSON, APIs, errors and DevOps automation, with real scripts from my repos.`  
  now: `Shell scripting vs Python with runnable examples, and where pandas, pytest and pip fit: CSV and JSON data, testing scripts, packages and DevOps automation.`
- **source added**: pandas: IO tools (text, CSV, HDF5, ...) (https://pandas.pydata.org/docs/user_guide/io.html)
- **source added**: pytest: Get Started (https://docs.pytest.org/en/stable/getting-started.html)
- **source added**: pytest: How to use unittest-based tests with pytest (https://docs.pytest.org/en/stable/how-to/unittest.html)
- **source added**: pip documentation (https://pip.pypa.io/en/stable/)
- **source added**: Bats-core: Bash Automated Testing System (https://bats-core.readthedocs.io/)
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -2333,0 +2334,10 @@
+## Where pandas, pytest and pip fit
+
+Searches like "shell scripting vs pandas" or "shell scripting vs pytest" usually compare a shell habit with one Python tool, not with the whole language. Here is how the three most common ones line up.
+
+**pandas vs shell text tools.** pandas is a third-party Python library for tables. `pandas.read_csv()` loads a CSV into a DataFrame with quoted fields handled and a type per column, and from there you filter, group, join and write it back out. The shell equivalent is a pipeline of `cut`, `sort`, `uniq -c`, `awk` and `join`. The pipeline needs nothing installed and streams a file of any size line by line; pandas holds the data in memory, but it gets quoting, missing values and joins right without parsing code of your own. My rule: a quick count over a log file is a pipeline. Quoted CSV, several files to join, or numbers I need to trust go to Python: the standard library's `csv` module when one pass is enough (as in the CSV section above), pandas when it's real table work. pandas is not in the standard library, so it's a dependency to install and pin.
+
+**pytest vs testing shell scripts.** pytest is a third-party test runner. It finds `test_*.py` files, runs the functions named `test_*` in them, and reports a failing plain `assert` with the values that differed. It tests Python code directly, and it can test a shell script as a black box: run it with `subprocess.run()` and assert on the exit code, stdout and stderr, as the `unittest` example in "Testing exit codes, stdout and stderr" does (pytest runs that `unittest` file unchanged, too). Bash has no test framework built in. If you want the tests themselves in shell, [Bats](https://bats-core.readthedocs.io/) is the usual choice, and ShellCheck, a linter rather than a test runner, catches a different class of mistakes.
+
+**pip vs the system package manager.** pip installs Python packages from PyPI into whichever environment runs it, which is why `python -m pip install` belongs inside a virtual environment. A shell script has no package manager of its own: its dependencies are the programs on `PATH` (`jq`, `curl`, `aws`), installed with `apt`, `apk` or `brew` and checked with `command -v`. That's the real trade: a shell script depends on the machine, a Python script depends on its environment, and both need pinned versions to behave the same next year.
+
```

## /blog/python-vs-go-vs-typescript

File: `improvements/content/blog/python-vs-go-vs-typescript.mdx`  
Fix: 2  
What changed: Title and seoTitle narrowed to the three-way types/errors/concurrency angle; one sentence linking to the owner page added to the first paragraph; owner page added first in related.
Front matter:

- **title**: was `Python vs Go vs TypeScript: Similarities, Differences, and When to Use Each`  
  now: `Python vs Go vs TypeScript: Types, Errors, Concurrency and Shipping, Side by Side`
- **seoTitle**: was `Python vs Go vs TypeScript: A Practical Comparison`  
  now: `Python vs Go vs TypeScript: Types, Errors and Concurrency`
- **related**: now `blog/typescript-advantages-over-python-and-go, blog/python-vs-typescript, blog/roboshop-ai-architecture, blog/learning-typescript-real-project-jithendar-com`
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -1 +1 @@
-This comparison does not rank Python, Go and TypeScript. It shows the same small programs written three ways, explains the three type systems, lists the behavioural differences that cause real bugs, and covers how each one is shipped. It ends with a real request path in my RoboShop AI project where a TypeScript storefront, a Python gateway and a Go service all handle the same currency data. You need basic programming ideas and at least one of the three languages.
+This comparison does not rank Python, Go and TypeScript. It shows the same small programs written three ways, explains the three type systems, lists the behavioural differences that cause real bugs, and covers how each one is shipped. It ends with a real request path in my RoboShop AI project where a TypeScript storefront, a Python gateway and a Go service all handle the same currency data. You need basic programming ideas and at least one of the three languages. If you only want the case for TypeScript as the default for web apps and APIs, and where it loses, read [Advantages of TypeScript over Python and Go](/blog/typescript-advantages-over-python-and-go).
```

## /blog/python-vs-typescript

File: `improvements/content/blog/python-vs-typescript.mdx`  
Fix: 2  
What changed: Title and seoTitle narrowed to the side-by-side code angle (no longer "Python vs TypeScript"); one sentence linking to the owner page added to the end of the short-answer section; owner page added first in related.
Front matter:

- **title**: was `Python vs TypeScript: What They Have in Common, How They Differ, and When I Use Each`  
  now: `Python and TypeScript Side by Side: Type Systems, Runtime Traps and Real Code From My Projects`
- **seoTitle**: was `Python vs TypeScript: Similarities, Differences and Examples`  
  now: `Python and TypeScript Code Side by Side: Types and Traps`
- **related**: now `blog/typescript-advantages-over-python-and-go, blog/fastapi-and-fastmcp-ai-projects, blog/roboshop-ai-architecture, blog/moks-rag-and-skills-design`
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -8 +8 @@
-In both, a separate tool checks the types. TypeScript projects usually run it in the build; Python projects often treat it as optional. Neither language is better in general. This comparison shows the details that differ, with runnable examples and real code from my projects.
+In both, a separate tool checks the types. TypeScript projects usually run it in the build; Python projects often treat it as optional. Neither language is better in general. This comparison shows the details that differ, with runnable examples and real code from my projects. If your question is which one to pick for a web app or an API, I wrote that up separately: [when TypeScript is the better choice over Python and Go](/blog/typescript-advantages-over-python-and-go).
```

## /projects/roboshop-ai

File: `improvements/content/projects/roboshop-ai.mdx`  
Fix: 3, 14, 15  
What changed: New title and seoTitle; seoDescription added; new "## What is RoboShop?" overview (three paragraphs) at the top and a "## About this project" heading over the old first paragraph; Delivery section corrected (images go to ghcr.io, not Amazon ECR, per the roboshop-ai-app README); two related entries added.
Front matter:

- **title**: was `RoboShop AI: a microservices storefront with an AI shopping assistant`  
  now: `RoboShop AI: The RoboShop Microservices Demo Store, With an AI Shopping Assistant`
- **seoTitle**: was `RoboShop AI: Microservices Store with an AI Assistant`  
  now: `RoboShop: Microservices Demo Store with an AI Assistant`
- **seoDescription**: was `None`  
  now: `RoboShop is a demo robot store built as microservices: storefront, cart, catalogue, users, shipping and payments. RoboShop AI adds an AI assistant.`
- **related**: now `blog/roboshop-ai-microservices-architecture, blog/roboshop-ai-architecture, blog/roboshop-ai-shopping-agent`
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -1,0 +2,10 @@
+
+## What is RoboShop?
+
+RoboShop is a demo online store that sells robots. Instead of one application, it's built as a set of small services, each with one job and its own data: a storefront, user accounts, a product catalogue, a cart, shipping and payments. That split makes it a good practice project for Docker, Kubernetes, CI/CD and monitoring: you get real service-to-service calls, several databases and a message queue without building a shop from scratch.
+
+RoboShop AI is my version of it. It started from the open-source Robot Shop sample application (Apache 2.0) and keeps the same idea and the robot theme, with this set of services: a TypeScript storefront, a Python API gateway, MongoDB for accounts and the catalogue, Redis for carts, a Java shipping service on PostgreSQL, Razorpay for payments, and a shopping assistant called Moks. An MCP server lets AI clients search the catalogue and read the signed-in user's cart. The catalogue has twenty robots, and the product images are labelled concept renders.
+
+Two things are off until you switch them on: no language model is enabled by default (the super admin picks Amazon Bedrock or an approved Ollama endpoint in the admin area), and payments stay unavailable until Razorpay credentials are configured.
+
+## About this project
@@ -28 +38 @@
-Each workload has its own Dockerfile and Kubernetes manifest. Images are published to Amazon ECR from GitHub Actions, and applications are deployed from Git through an Argo CD catalog, so the cluster state is reviewed like code.
+Each workload has its own Dockerfile and Kubernetes manifest. Images are built by GitHub Actions and pushed to GitHub's container registry (`ghcr.io/mrjithendar`), and applications are deployed from Git through an Argo CD catalog, so the cluster state is reviewed like code.
```

## /blog/argocd-gitops-deploy-k3s-app-of-apps

File: `improvements/content/blog/argocd-gitops-deploy-k3s-app-of-apps.mdx`  
Fix: 4, 7  
What changed: "Update, 3 December 2026" callout replaced by an "Update, December 2026" callout at the top (keeps the 3 December facts, adds Contabo and both links); intro and three single sentences about mk4 put in the past tense; References link texts renamed to the current mrjithendar repo names (URLs were already correct).
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -3 +3,7 @@
-Every workload I run on mk4, my k3s cluster on Hetzner, gets there one of three ways: Terraform, Argo CD, or one GitHub Actions job running `kubectl`. This article is about the middle one. Argo CD deploys two of my systems: **MOKS**, my AI SRE portal, and **RoboShop AI**, a microservices demo shop. That is 26 Argo CD Applications and 110 Kubernetes objects, and nobody runs `kubectl apply` on any of them.
+:::callout{type="info" title="Update, December 2026"}
+jithendar.com now runs on a k3s cluster at Contabo, not on mk4, the Hetzner cluster this post describes. I've kept the post as a record of how Argo CD ran on mk4 on 20 November. How I built the new cluster: [Building a Contabo k3s cluster with Terraform, Ansible and GitHub Actions](/blog/contabo-k3s-terraform-ansible-github-actions). How the databases moved: [the PostgreSQL cutover](/blog/k3s-cluster-migration-postgres-cutover).
+
+Before the move, on 29 November, I took MOKS off mk4: `moks-root` and the eight Applications it wrote were deleted, and the 17 RoboShop Applications stayed. I left the MOKS files in Git as they are, so the app of apps in Step 4 still shows the pattern exactly as it ran. Since 2 December `/argocd` is behind Cloudflare Access.
+:::
+
+Every workload I ran on mk4, my k3s cluster on Hetzner, got there one of three ways: Terraform, Argo CD, or one GitHub Actions job running `kubectl`. This article is about the middle one. Argo CD deployed two of my systems: **MOKS**, my AI SRE portal, and **RoboShop AI**, a microservices demo shop. That was 26 Argo CD Applications and 110 Kubernetes objects, and nobody ran `kubectl apply` on any of them.
@@ -6,4 +11,0 @@
-
-:::callout{type="info" title="Update, 3 December 2026"}
-On 29 November I took MOKS off mk4: `moks-root` and the eight Applications it wrote were deleted. The 17 RoboShop Applications are still there. I left the MOKS files in Git as they are, so the app of apps in Step 4 still shows the pattern exactly as it ran. Since 2 December `/argocd` is behind Cloudflare Access, and the site has moved to a k3s cluster at Contabo.
-:::
@@ -27 +29 @@
-The cluster add-ons were once Argo CD Applications too; the kubernetes repository's test fixtures still contain them (metrics-server, cert-manager, Grafana, Prometheus, Loki, the OpenTelemetry Collector, Jaeger). The catalog code (`scripts/argocd/deploy.py`, `validate.py`) and an AppProject `mk-platform` remain, but the catalog's `kustomization.yaml` lists only that project, and its README says why: the add-ons are Terraform Helm releases now. On mk4 that project is not even applied; nothing uses it.
+The cluster add-ons were once Argo CD Applications too; the kubernetes repository's test fixtures still contain them (metrics-server, cert-manager, Grafana, Prometheus, Loki, the OpenTelemetry Collector, Jaeger). The catalog code (`scripts/argocd/deploy.py`, `validate.py`) and an AppProject `mk-platform` remain, but the catalog's `kustomization.yaml` lists only that project, and its README says why: the add-ons are Terraform Helm releases now. On mk4 that project was not even applied; nothing used it.
@@ -37 +39 @@
-- **Images the nodes can run.** mk4 is all arm64; an amd64-only image fails with `exec format error` no matter how green Argo CD looks.
+- **Images the nodes can run.** mk4 was all arm64; an amd64-only image fails with `exec format error` no matter how green Argo CD looks.
@@ -379 +381 @@
-How fast is "automatic"? Argo CD checks Git every `timeout.reconciliation`, which on mk4 is the default **120 s plus up to 60 s of jitter**, so a merge reaches the cluster within about three minutes. You can see it in the history: `moks-foundation` synced at least five revisions on 20 November alone.
+How fast is "automatic"? Argo CD checks Git every `timeout.reconciliation`, which on mk4 was the default **120 s plus up to 60 s of jitter**, so a merge reaches the cluster within about three minutes. You can see it in the history: `moks-foundation` synced at least five revisions on 20 November alone.
@@ -544,3 +546,3 @@
-- [moks-tech/kubernetes](https://github.com/mrjithendar/k8s-deployments): `minikube-infrastructure/argocd.tf`, `deploy/minikube/argocd/values.yaml`, `deploy/minikube/applications/`, `scripts/argocd/`
-- [mrjithendar/moks-sre](https://github.com/mrjithendar/moks-sre-agent): `deploy/argocd/`, `deploy/helm/moks/templates/_helpers.tpl`, `scripts/deploy-hetzner.sh`, `scripts/setup-argocd-ci.sh`, `docs/ARGOCD_APP_SPLIT.md`, `.github/workflows/ci.yml`; pull requests #40, #56, #75, #77, #85, #90, #91
-- [mrjithendar/roboshop-ai](https://github.com/mrjithendar/roboshop-ai-app): `argocd-k3s/`
+- [mrjithendar/k8s-deployments](https://github.com/mrjithendar/k8s-deployments) (formerly moks-tech/kubernetes): `minikube-infrastructure/argocd.tf`, `deploy/minikube/argocd/values.yaml`, `deploy/minikube/applications/`, `scripts/argocd/`
+- [mrjithendar/moks-sre-agent](https://github.com/mrjithendar/moks-sre-agent) (formerly moks-sre): `deploy/argocd/`, `deploy/helm/moks/templates/_helpers.tpl`, `scripts/deploy-hetzner.sh`, `scripts/setup-argocd-ci.sh`, `docs/ARGOCD_APP_SPLIT.md`, `.github/workflows/ci.yml`; pull requests #40, #56, #75, #77, #85, #90, #91
+- [mrjithendar/roboshop-ai-app](https://github.com/mrjithendar/roboshop-ai-app) (formerly roboshop-ai): `argocd-k3s/`
```

## /blog/argocd-k3s-hetzner-terraform-helm

File: `improvements/content/blog/argocd-k3s-hetzner-terraform-helm.mdx`  
Fix: 4, 7  
What changed: "Update, 3 December 2026" callout replaced by an "Update, December 2026" callout at the top (keeps the 3 December facts, adds Contabo and both links); first sentence put in the past tense; sources title and the three "Git references" headings renamed to the current repo names. All pinned links were checked: the commits and file paths exist.
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -3 +3,7 @@
-Argo CD runs on mk4, my k3s cluster on Hetzner Cloud, and answers at [jithendar.com/argocd](https://jithendar.com/argocd). It keeps 26 Applications in sync with Git: the MOKS SRE portal and the RoboShop demo shop. This article covers the part those Applications take for granted: **how Argo CD itself got onto the cluster**.
+:::callout{type="info" title="Update, December 2026"}
+jithendar.com now runs on a k3s cluster at Contabo, not on mk4. The install below is mk4's as it was on 20 November, and I've kept it as a record. How I built the new cluster: [Building a Contabo k3s cluster with Terraform, Ansible and GitHub Actions](/blog/contabo-k3s-terraform-ansible-github-actions). How the databases moved: [the PostgreSQL cutover](/blog/k3s-cluster-migration-postgres-cutover).
+
+Two more things changed after I wrote this. On 29 November I took MOKS off mk4, so its nine Applications (`moks-root` and the eight it wrote) were deleted and the 17 RoboShop Applications stayed. On 2 December `/argocd` went behind Cloudflare Access, the first item under [What's next](#whats-next) ([why it couldn't wait](/blog/deceptive-pages-safe-browsing-postmortem-jithendar-com)).
+:::
+
+Argo CD ran on mk4, my k3s cluster on Hetzner Cloud, and answered at [jithendar.com/argocd](https://jithendar.com/argocd). It kept 26 Applications in sync with Git: the MOKS SRE portal and the RoboShop demo shop. This article covers the part those Applications take for granted: **how Argo CD itself got onto the cluster**.
@@ -8,4 +13,0 @@
-
-:::callout{type="info" title="Update, 3 December 2026"}
-Three things changed after I wrote this. On 29 November I took MOKS off mk4, so its nine Applications (`moks-root` and the eight it wrote) are gone; the 17 RoboShop Applications are still there. On 2 December `/argocd` went behind Cloudflare Access, the first item under [What's next](#whats-next) ([why it couldn't wait](/blog/deceptive-pages-safe-browsing-postmortem-jithendar-com)). And I'm moving everything off mk4 to a new k3s cluster at Contabo. The install below is mk4's as it was on 20 November.
-:::
@@ -622 +624 @@
-**moks-tech/kubernetes** at [`b74771b`](https://github.com/mrjithendar/k8s-deployments/tree/b74771b2b618e4e8c6b5bacc1b57ad5ffcbe1347):
+**mrjithendar/k8s-deployments** (formerly moks-tech/kubernetes) at [`b74771b`](https://github.com/mrjithendar/k8s-deployments/tree/b74771b2b618e4e8c6b5bacc1b57ad5ffcbe1347):
@@ -642,3 +644,3 @@
-**mrjithendar/moks-sre** at [`cd2f58f`](https://github.com/mrjithendar/moks-sre-agent/tree/cd2f58fd004ca0b37016a136b320db4ef14971b2/deploy/argocd): `deploy/argocd/hetzner/root.yaml`, `apps/`, `project-root.yaml`.
-
-**mrjithendar/roboshop-ai** at [`d33b00d`](https://github.com/mrjithendar/roboshop-ai-app/tree/d33b00d703a46864fa2e90c474cfdd26baba4f27/argocd-k3s): `argocd-k3s/`, the RoboShop Applications and project.
+**mrjithendar/moks-sre-agent** (formerly moks-sre) at [`cd2f58f`](https://github.com/mrjithendar/moks-sre-agent/tree/cd2f58fd004ca0b37016a136b320db4ef14971b2/deploy/argocd): `deploy/argocd/hetzner/root.yaml`, `apps/`, `project-root.yaml`.
+
+**mrjithendar/roboshop-ai-app** (formerly roboshop-ai) at [`d33b00d`](https://github.com/mrjithendar/roboshop-ai-app/tree/d33b00d703a46864fa2e90c474cfdd26baba4f27/argocd-k3s): `argocd-k3s/`, the RoboShop Applications and project.
```

## /blog/cloudnativepg-postgres-cluster-minikube-terraform

File: `improvements/content/blog/cloudnativepg-postgres-cluster-minikube-terraform.mdx`  
Fix: 4  
What changed: "Update, 3 December 2026" callout replaced by an "Update, December 2026" callout at the top with both links; five present-tense statements about mk4 put in the past tense.
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -3 +3,5 @@
-Until November 2026, every application on `mk4` (the cluster that runs this website, the MOKS SRE portal, Harbor and RoboShop AI) brought its own PostgreSQL: one single-replica pod each, four in total, four sets of credentials, four volumes and no failover. This article explains how I replaced that with **one shared, highly available PostgreSQL 18 cluster**, managed by the CloudNativePG operator and installed as Helm releases from Terraform. It covers why I made each choice, the exact files, how it was deployed, and a troubleshooting FAQ built from the errors I actually hit.
+:::callout{type="info" title="Update, December 2026"}
+jithendar.com now runs on a k3s cluster at Contabo, which runs CloudNativePG too. The databases went over with `pg_dump` and `pg_restore`: [how I moved them](/blog/k3s-cluster-migration-postgres-cutover). How I built the new cluster: [Building a Contabo k3s cluster with Terraform, Ansible and GitHub Actions](/blog/contabo-k3s-terraform-ansible-github-actions). Everything below is the cluster on `mk4`, the Hetzner cluster, as it was on 14 November, kept as a record.
+:::
+
+Until November 2026, every application on `mk4` (the cluster that ran this website, the MOKS SRE portal, Harbor and RoboShop AI at the time) brought its own PostgreSQL: one single-replica pod each, four in total, four sets of credentials, four volumes and no failover. This article explains how I replaced that with **one shared, highly available PostgreSQL 18 cluster**, managed by the CloudNativePG operator and installed as Helm releases from Terraform. It covers why I made each choice, the exact files, how it was deployed, and a troubleshooting FAQ built from the errors I actually hit.
@@ -7,5 +11 @@
-I built it on 9 November 2026, when `mk4` was still an 8-node Minikube cluster on one server. A day later mk4 moved to **k3s on Hetzner Cloud** (one control-plane node and three `cax21` Arm workers in Falkenstein), and Terraform installed the same releases there. Everything below describes the k3s cluster, read from the repositories and from `kubectl` on 14 November 2026; the Minikube story is kept where it explains a decision. Versions are what `mk4` runs, not recommendations: CloudNativePG 1.30.1 (chart `cloudnative-pg` 0.29.1), chart `cluster` 0.9.0, PostgreSQL 18, local-path-provisioner v0.0.37, k3s v1.37.2+k3s1, Istio 1.30.7.
-
-:::callout{type="info" title="Update, 3 December 2026"}
-The site has since moved to a k3s cluster at Contabo, which runs CloudNativePG too. The databases went over with `pg_dump` and `pg_restore`: [how I moved them](/blog/k3s-cluster-migration-postgres-cutover). Everything below is the cluster on mk4 as it was on 14 November.
-:::
+I built it on 9 November 2026, when `mk4` was still an 8-node Minikube cluster on one server. A day later mk4 moved to **k3s on Hetzner Cloud** (one control-plane node and three `cax21` Arm workers in Falkenstein), and Terraform installed the same releases there. Everything below describes that k3s cluster, read from the repositories and from `kubectl` on 14 November 2026; the Minikube story is kept where it explains a decision. Versions are what `mk4` ran, not recommendations: CloudNativePG 1.30.1 (chart `cloudnative-pg` 0.29.1), chart `cluster` 0.9.0, PostgreSQL 18, local-path-provisioner v0.0.37, k3s v1.37.2+k3s1, Istio 1.30.7.
@@ -118 +118 @@
-Every application namespace on `mk4` is in the Istio mesh. The database namespace is deliberately not. CloudNativePG brings its own TLS between instances and its own short-lived `initdb` and `join` jobs, and a proxy in front of replication adds nothing but another thing to debug. Meshed clients still connect without any extra configuration, because Istio's automatic mTLS notices the destination has no sidecar and sends plain TCP.
+Every application namespace on `mk4` was in the Istio mesh. The database namespace deliberately was not. CloudNativePG brings its own TLS between instances and its own short-lived `initdb` and `join` jobs, and a proxy in front of replication adds nothing but another thing to debug. Meshed clients still connect without any extra configuration, because Istio's automatic mTLS notices the destination has no sidecar and sends plain TCP.
@@ -432 +432 @@
-Every instance runs a metrics exporter on port 9187. `mk4`'s Prometheus is a plain Deployment without the Prometheus Operator, so instead of a `PodMonitor` the access chart adds a headless Service, and Prometheus finds the pods through DNS:
+Every instance runs a metrics exporter on port 9187. `mk4`'s Prometheus was a plain Deployment without the Prometheus Operator, so instead of a `PodMonitor` the access chart adds a headless Service, and Prometheus finds the pods through DNS:
@@ -561 +561 @@
-**Step 1: Backups first.** Base backups and the WAL archive to a private Cloudflare R2 bucket, through the Barman Cloud plugin, are in the configuration but switched off on mk4: Terraform turns them on only when `postgres_backups` is set and the credentials Secret exists. Replicas protect against a lost node, not against a bad migration or a dropped table. With every application in one place, an object-store backup (base backups plus WAL archive) is the first thing to add.
+**Step 1: Backups first.** Base backups and the WAL archive to a private Cloudflare R2 bucket, through the Barman Cloud plugin, are in the configuration but were switched off on mk4: Terraform turns them on only when `postgres_backups` is set and the credentials Secret exists. Replicas protect against a lost node, not against a bad migration or a dropped table. With every application in one place, an object-store backup (base backups plus WAL archive) is the first thing to add.
@@ -674 +674 @@
-An upgrade note: in CloudNativePG 1.30 (what `mk4` runs), `passwordSecret` plus the `cnpg.io/reload` label is the documented way to supply a role's password. The project's development documentation already describes `passwordSecret` as deprecated in favour of a new `password` stanza. Read the release notes before upgrading the operator past 1.30, and expect to change the role definitions in `postgres.tf`.
+An upgrade note: in CloudNativePG 1.30 (what `mk4` ran), `passwordSecret` plus the `cnpg.io/reload` label is the documented way to supply a role's password. The project's development documentation already describes `passwordSecret` as deprecated in favour of a new `password` stanza. Read the release notes before upgrading the operator past 1.30, and expect to change the role definitions in `postgres.tf`.
```

## /blog/github-actions-runners-k3s-arc-terraform

File: `improvements/content/blog/github-actions-runners-k3s-arc-terraform.mdx`  
Fix: 4  
What changed: "Update, December 2026" callout at the top; the first paragraph no longer says every job "now runs on mk4" (the post itself says they moved back the same day); three other present-tense statements about mk4 put in the past tense.
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -3 +3,5 @@
-Every GitHub Actions job in my organization, **mrjithendar**, now runs on **mk4**, my k3s cluster on Hetzner Cloud: 52 jobs in 10 repositories, from Terraform plans to Docker image builds. Each job gets a fresh pod that's deleted when the job ends. This article shows how that's built and how it's deployed. It also covers everything that broke on the way there, on a single day, 21 November 2026.
+:::callout{type="info" title="Update, December 2026"}
+jithendar.com now runs on a k3s cluster at Contabo, not on mk4, the Hetzner cluster in this post. Everything below is mk4 as it was on 21 November, kept as a record. How I built the new cluster: [Building a Contabo k3s cluster with Terraform, Ansible and GitHub Actions](/blog/contabo-k3s-terraform-ansible-github-actions). How the databases moved: [the PostgreSQL cutover](/blog/k3s-cluster-migration-postgres-cutover).
+:::
+
+On 21 November 2026, every GitHub Actions job in my organization, **mrjithendar**, moved to **mk4**, my k3s cluster on Hetzner Cloud: 52 jobs in 10 repositories, from Terraform plans to Docker image builds. Each job got a fresh pod that was deleted when the job ended. This article shows how that's built and how it's deployed. It also covers everything that broke on the way there, on a single day, 21 November 2026.
@@ -19 +23 @@
-GitHub-hosted runners are good, but they live outside the cluster. Every image build starts with an empty cache, and the arm64 ones are a separate pool. I already run a 3-worker arm64 cluster that sits mostly idle between deploys, so it was the obvious place for CI.
+GitHub-hosted runners are good, but they live outside the cluster. Every image build starts with an empty cache, and the arm64 ones are a separate pool. I already ran a 3-worker arm64 cluster that sat mostly idle between deploys, so it was the obvious place for CI.
@@ -81 +85 @@
-mk4's add-ons (Istio, cert-manager, Gatekeeper, monitoring, Argo CD and now the runners) are all `helm_release`s in one Terraform root, `minikube-infrastructure/`. A workflow applies it on every merge to `master`. The runners are one more file in that root.
+mk4's add-ons (Istio, cert-manager, Gatekeeper, monitoring, Argo CD and then the runners) were all `helm_release`s in one Terraform root, `minikube-infrastructure/`. A workflow applies it on every merge to `master`. The runners are one more file in that root.
@@ -128 +132 @@
-`runners` started at `baseline` too. It became `privileged` for the Docker daemon ([issue 6](#6-no-docker-daemon)). Neither namespace is in the Istio mesh: nothing on mk4 calls a runner, and a runner calls nothing on mk4.
+`runners` started at `baseline` too. It became `privileged` for the Docker daemon ([issue 6](#6-no-docker-daemon)). Neither namespace was in the Istio mesh: nothing on mk4 called a runner, and a runner called nothing on mk4.
```

## /blog/istio-service-mesh-minikube-features-setup-troubleshooting

File: `improvements/content/blog/istio-service-mesh-minikube-features-setup-troubleshooting.mdx`  
Fix: 4  
What changed: "Update, December 2026" callout at the top; the "on my cluster" bullet, the versions sentence, the front-door paragraph and two upgrade/backup bullets put in the past tense.
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -2,0 +3,4 @@
+:::callout{type="info" title="Update, December 2026"}
+jithendar.com now runs on a k3s cluster at Contabo, not on `mk4`, the Hetzner cluster in the "on my cluster" notes below. Istio is still the mesh there, and its ingress gateway still terminates TLS, with HAProxy on the workers in front of it instead of a Hetzner load balancer. I've kept the mk4 notes as they were. How I built the new cluster: [Building a Contabo k3s cluster with Terraform, Ansible and GitHub Actions](/blog/contabo-k3s-terraform-ansible-github-actions). How the databases moved: [the PostgreSQL cutover](/blog/k3s-cluster-migration-postgres-cutover).
+:::
+
@@ -8,3 +12,3 @@
-- **The "on my cluster" notes.** How Istio runs on `mk4`, the k3s cluster on Hetzner Cloud (one control-plane node and three Arm workers) that hosts this website, the MOKS SRE portal, RoboShop AI, Harbor and my tooling. On `mk4` the Istio ingress gateway is now the **only** way in, and every meshed namespace runs STRICT mutual TLS. The notes come from my `kubernetes` repository (formerly `miniKube`) and from read-only `kubectl` and `istioctl` checks on 9 November 2026, when mk4 was still a Minikube cluster on one server; they were updated for k3s on 14 November 2026.
-
-Versions quoted here (Istio 1.30.7, Kiali 2.34.0, k3s v1.37.2+k3s1) are what `mk4` runs, not recommendations. Istio's [supported releases page](https://istio.io/latest/docs/releases/supported-releases/) lists Kubernetes 1.32 to 1.36 for Istio 1.30, so `mk4` is one Kubernetes minor ahead of its mesh; Istio 1.31 adds 1.37. Check that table before you pick versions.
+- **The "on my cluster" notes.** How Istio ran on `mk4`, the k3s cluster on Hetzner Cloud (one control-plane node and three Arm workers) that hosted this website, the MOKS SRE portal, RoboShop AI, Harbor and my tooling. On `mk4` the Istio ingress gateway was the **only** way in, and every meshed namespace ran STRICT mutual TLS. The notes come from my `kubernetes` repository (formerly `miniKube`) and from read-only `kubectl` and `istioctl` checks on 9 November 2026, when mk4 was still a Minikube cluster on one server; they were updated for k3s on 14 November 2026.
+
+Versions quoted here (Istio 1.30.7, Kiali 2.34.0, k3s v1.37.2+k3s1) are what `mk4` ran, not recommendations. Istio's [supported releases page](https://istio.io/latest/docs/releases/supported-releases/) lists Kubernetes 1.32 to 1.36 for Istio 1.30, so `mk4` was one Kubernetes minor ahead of its mesh; Istio 1.31 adds 1.37. Check that table before you pick versions.
@@ -215 +219 @@
-The figure shows mk4 on 9 November 2026, still on Minikube, where HAProxy on the server forwarded ports 80 and 443. Since 10 November mk4 runs on k3s on Hetzner Cloud, and the front door is a Hetzner load balancer, `mk4-edge` (LB11), which Hetzner's cloud controller creates for the gateway's `LoadBalancer` Service. It forwards 80 and 443 over the private network to the gateway's NodePorts (31080 and 31443) with a PROXY protocol header, which the gateway still requires. Everything after the front door is unchanged.
+The figure shows mk4 on 9 November 2026, still on Minikube, where HAProxy on the server forwarded ports 80 and 443. From 10 November mk4 ran on k3s on Hetzner Cloud, and the front door was a Hetzner load balancer, `mk4-edge` (LB11), which Hetzner's cloud controller created for the gateway's `LoadBalancer` Service. It forwarded 80 and 443 over the private network to the gateway's NodePorts (31080 and 31443) with a PROXY protocol header, which the gateway still required. Everything after the front door is unchanged.
@@ -477,2 +481,2 @@
-- **Upgrade with revisions.** Install the new istiod with `--set revision=1-31-0`, move one namespace at a time (`istio.io/rev=1-31-0`, restart), then remove the old one. `mk4` needs this next: Istio 1.31 is the first release that lists Kubernetes 1.37.
-- **Back up Istio objects and the root CA.** A Velero backup of the Istio CRDs and the `istio-ca-secret` in `istio-system` gives a point-in-time restore; losing the root CA means every workload must restart for new certificates. mk4 has no Velero (on Minikube a `velero` namespace existed without the server), so this is still a plan.
+- **Upgrade with revisions.** Install the new istiod with `--set revision=1-31-0`, move one namespace at a time (`istio.io/rev=1-31-0`, restart), then remove the old one. `mk4` needed this next: Istio 1.31 is the first release that lists Kubernetes 1.37.
+- **Back up Istio objects and the root CA.** A Velero backup of the Istio CRDs and the `istio-ca-secret` in `istio-system` gives a point-in-time restore; losing the root CA means every workload must restart for new certificates. mk4 had no Velero (on Minikube a `velero` namespace existed without the server), so on mk4 this stayed a plan.
```

## /blog/logging-tracing-observability-jithendar-com

File: `improvements/content/blog/logging-tracing-observability-jithendar-com.mdx`  
Fix: 4  
What changed: "Update, December 2026" callout at the top; first sentence now says the site ran on mk4 when this was written.
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -1 +1,5 @@
-jithendar.com is a Next.js site I run myself on **mk4**, a k3s cluster on Hetzner Cloud with one control-plane node and three workers. (The observations below are from 4 November 2026, when mk4 was a five-node Minikube cluster on one server with Traefik in front; the telemetry pipeline moved with it unchanged, and the Istio ingress gateway has since replaced Traefik.) When something breaks I want three answers fast: *what failed*, *where did the time go*, and *is it still happening*. This article shows how the site answers them with structured logs in Loki, traces in Jaeger and metrics in Prometheus, all tied together by one trace id, and walks through a real slow-request investigation.
+:::callout{type="info" title="Update, December 2026"}
+jithendar.com now runs on a k3s cluster at Contabo, not on mk4, the Hetzner cluster this post describes, and Grafana, Prometheus and Loki moved with it. I've kept the findings below as they were on 4 and 6 November. How I built the new cluster: [Building a Contabo k3s cluster with Terraform, Ansible and GitHub Actions](/blog/contabo-k3s-terraform-ansible-github-actions). How the databases moved: [the PostgreSQL cutover](/blog/k3s-cluster-migration-postgres-cutover).
+:::
+
+jithendar.com is a Next.js site I run myself. When I wrote this it ran on **mk4**, a k3s cluster on Hetzner Cloud with one control-plane node and three workers. (The observations below are from 4 November 2026, when mk4 was a five-node Minikube cluster on one server with Traefik in front; the telemetry pipeline moved with it unchanged, and the Istio ingress gateway has since replaced Traefik.) When something breaks I want three answers fast: *what failed*, *where did the time go*, and *is it still happening*. This article shows how the site answers them with structured logs in Loki, traces in Jaeger and metrics in Prometheus, all tied together by one trace id, and walks through a real slow-request investigation.
```

## /blog/moks-observability-logging-tracing-ai-agent-monitoring

File: `improvements/content/blog/moks-observability-logging-tracing-ai-agent-monitoring.mdx`  
Fix: 4  
What changed: "Update, December 2026" callout at the top; five present-tense statements about mk4 put in the past tense.
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -0,0 +1,4 @@
+
+:::callout{type="info" title="Update, December 2026"}
+jithendar.com now runs on a k3s cluster at Contabo, and MOKS came off mk4, the Hetzner cluster in this post, on 29 November. The review below is a record of MOKS on mk4 in early November. How I built the new cluster: [Building a Contabo k3s cluster with Terraform, Ansible and GitHub Actions](/blog/contabo-k3s-terraform-ansible-github-actions). How the databases moved: [the PostgreSQL cutover](/blog/k3s-cluster-migration-postgres-cutover).
+:::
@@ -4 +8 @@
-This article shows how MOKS observes itself with structured logs, metrics and OpenTelemetry traces, how one trace follows a question through every LangGraph node, tool call and model call, and what a review on the live mk4 cluster on 4 November 2026 found and fixed. mk4 was then a Minikube cluster on one server; since 10 November 2026 it runs on k3s on Hetzner Cloud (one control-plane node and three Arm workers), with the same observability stack reinstalled from the same Terraform. I label claims as **Implemented** (in code, usually tested), **Configured** (Helm chart or the cluster's `tools` repository), **Observed** (seen on mk4, from build `11d3e6a`) or **Not verified**.
+This article shows how MOKS observes itself with structured logs, metrics and OpenTelemetry traces, how one trace follows a question through every LangGraph node, tool call and model call, and what a review on the live mk4 cluster on 4 November 2026 found and fixed. mk4 was then a Minikube cluster on one server; from 10 November 2026 it ran on k3s on Hetzner Cloud (one control-plane node and three Arm workers), with the same observability stack reinstalled from the same Terraform. I label claims as **Implemented** (in code, usually tested), **Configured** (Helm chart or the cluster's `tools` repository), **Observed** (seen on mk4, from build `11d3e6a`) or **Not verified**.
@@ -42 +46 @@
-MOKS's `prom_query`, `loki_logs` and `k8s_*` tools read the clusters it investigates, and on mk4 that is the same Prometheus and Loki that store MOKS's own telemetry.
+MOKS's `prom_query`, `loki_logs` and `k8s_*` tools read the clusters it investigates, and on mk4 that was the same Prometheus and Loki that stored MOKS's own telemetry.
@@ -255 +259 @@
-mk4 has no Alertmanager, so these notify nobody; that is a known gap, not a design choice. The dashboard, provisioned into Grafana's MOKS folder, gained panels for unused model answers, retries and fallbacks, embedding calls, event streams, the job backlog, the collector's span counts and MOKS warning and error lines.
+mk4 had no Alertmanager, so these notified nobody; that is a known gap, not a design choice. The dashboard, provisioned into Grafana's MOKS folder, gained panels for unused model answers, retries and fallbacks, embedding calls, event streams, the job backlog, the collector's span counts and MOKS warning and error lines.
@@ -265 +269 @@
-**2. Read the trace.** There is no Jaeger ingress on mk4; use a port-forward for the UI, or the API through the Kubernetes API server. The longest `node` is where the time went, `llm.complete` shows model latency and tokens, and a `tool` span whose `moks.outcome` is not `ok` names the failing dependency.
+**2. Read the trace.** There was no Jaeger ingress on mk4; use a port-forward for the UI, or the API through the Kubernetes API server. The longest `node` is where the time went, `llm.complete` shows model latency and tokens, and a `tool` span whose `moks.outcome` is not `ok` names the failing dependency.
@@ -322 +326 @@
-- Jaeger stores traces in memory only, and mk4 has no Alertmanager.
+- Jaeger stores traces in memory only, and mk4 had no Alertmanager.
```

## /blog/valkey-redis-sentinel-minikube-terraform

File: `improvements/content/blog/valkey-redis-sentinel-minikube-terraform.mdx`  
Fix: 4  
What changed: "Update, 3 December 2026" callout replaced by an "Update, December 2026" callout at the top with both links; five present-tense statements about mk4 put in the past tense.
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -4 +4,5 @@
-Until November 2026, four applications on `mk4` (the cluster that runs this website, Harbor and RoboShop AI) each ran their own Redis: one single pod each, no replica, no failover, four passwords typed into four Secrets. This article explains how I replaced them with **one shared, highly available Valkey** (the open source, Redis-compatible fork): a primary and a replica on two nodes, Sentinel failover, a proxy that hides the failover from applications, and one ACL user and database range per application. Everything is installed from Terraform as Helm releases, next to the [shared PostgreSQL cluster](/blog/cloudnativepg-postgres-cluster-minikube-terraform) I built the same week.
+:::callout{type="info" title="Update, December 2026"}
+jithendar.com now runs on a k3s cluster at Contabo, and the same Terraform also installs this Valkey there. Everything below is `mk4`, the Hetzner cluster, as it was on 14 November, kept as a record. How I built the new cluster: [Building a Contabo k3s cluster with Terraform, Ansible and GitHub Actions](/blog/contabo-k3s-terraform-ansible-github-actions). How the databases moved: [the PostgreSQL cutover](/blog/k3s-cluster-migration-postgres-cutover).
+:::
+
+Until November 2026, four applications on `mk4` (the cluster that ran this website, Harbor and RoboShop AI at the time) each ran their own Redis: one single pod each, no replica, no failover, four passwords typed into four Secrets. This article explains how I replaced them with **one shared, highly available Valkey** (the open source, Redis-compatible fork): a primary and a replica on two nodes, Sentinel failover, a proxy that hides the failover from applications, and one ACL user and database range per application. Everything is installed from Terraform as Helm releases, next to the [shared PostgreSQL cluster](/blog/cloudnativepg-postgres-cluster-minikube-terraform) I built the same week.
@@ -8,5 +12 @@
-I built it on 9 November 2026 on Minikube, with three pods. A day later mk4 moved to **k3s on Hetzner Cloud** (one control-plane node and three `cax21` Arm workers), where it runs two. Everything below describes the k3s cluster, read from the repositories and from `kubectl` on 14 November 2026; measurements from the Minikube days are marked. Versions are what `mk4` runs, not recommendations: Valkey 9.1.0 (Redis protocol 7.2.4), chart `cloudpirates/valkey` 0.25.16, HAProxy 3.4, `redis_exporter` 1.95.0, RedisInsight 3.8.0, k3s v1.37.2+k3s1, Istio 1.30.7.
-
-:::callout{type="info" title="Update, 3 December 2026"}
-The same Terraform also installs this Valkey on the k3s cluster at Contabo, where the site now runs. Everything below is mk4 as it was on 14 November.
-:::
+I built it on 9 November 2026 on Minikube, with three pods. A day later mk4 moved to **k3s on Hetzner Cloud** (one control-plane node and three `cax21` Arm workers), where it ran two. Everything below describes that k3s cluster, read from the repositories and from `kubectl` on 14 November 2026; measurements from the Minikube days are marked. Versions are what `mk4` ran, not recommendations: Valkey 9.1.0 (Redis protocol 7.2.4), chart `cloudpirates/valkey` 0.25.16, HAProxy 3.4, `redis_exporter` 1.95.0, RedisInsight 3.8.0, k3s v1.37.2+k3s1, Istio 1.30.7.
@@ -58 +58 @@
-I needed one chart that runs Valkey, Sentinel **and** a master proxy in the same pod, uses the official `valkey/valkey` image (multi-arch; `mk4` is arm64) and supports `existingSecret` for the admin password. `cloudpirates/valkey` does all three and is published as an OCI chart on Docker Hub.
+I needed one chart that runs Valkey, Sentinel **and** a master proxy in the same pod, uses the official `valkey/valkey` image (multi-arch; `mk4` was arm64) and supports `existingSecret` for the admin password. `cloudpirates/valkey` does all three and is published as an OCI chart on Docker Hub.
@@ -432 +432 @@
-`mk4`'s Prometheus has no Prometheus Operator, so the access chart adds a headless Service `valkey-metrics-pods` for DNS discovery of the three exporters (job `redis`). A Grafana dashboard (`platform-redis.json`) shows the replication group, memory, clients and commands per database. Four alerts:
+`mk4`'s Prometheus had no Prometheus Operator, so the access chart adds a headless Service `valkey-metrics-pods` for DNS discovery of the three exporters (job `redis`). A Grafana dashboard (`platform-redis.json`) shows the replication group, memory, clients and commands per database. Four alerts:
@@ -547 +547 @@
-All three moves were done on 9 November 2026, and no application on `mk4` runs its own Redis any more.
+All three moves were done on 9 November 2026, and after that no application on `mk4` ran its own Redis.
```

## /blog/bge-m3-ollama-pgvector-moks-sre-retire-opensearch

File: `improvements/content/blog/bge-m3-ollama-pgvector-moks-sre-retire-opensearch.mdx`  
Fix: 6  
What changed: "Update, 3 December 2026" callout replaced by "Update, December 2026: what replaced what" at the top. Note: for MOKS itself pgvector was NOT replaced (moks-sre-agent docs/SHARED_KNOWLEDGE.md: its own index is unchanged, Qdrant sre_knowledge is a second source); only seo-agent's article index moved to Qdrant. The callout says exactly that.
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -2,0 +3,4 @@
+:::callout{type="info" title="Update, December 2026: what replaced what"}
+On 26 November bge-m3 moved into the `rag` namespace, where the [shared RAG platform](/blog/shared-hybrid-rag-platform-qdrant-bge-m3-k3s-hetzner) serves it to every caller next to Qdrant, and the `embeddings` namespace below is gone. Since early December seo-agent's article index, the one behind Ask the Blog, isn't in pgvector any more: it's the `cms_content` collection in Qdrant. MOKS's own pgvector knowledge index is unchanged, and MOKS also searches the platform's `sre_knowledge` collection in Qdrant as a second source when it triages. On 29 November I took MOKS off mk4, and the site now runs on a k3s cluster at Contabo. What follows is the move as I made it on 19 November.
+:::
+
@@ -6,4 +9,0 @@
-
-:::callout{type="info" title="Update, 3 December 2026"}
-On 26 November bge-m3 moved into the `rag` namespace, where the [shared RAG platform](/blog/shared-hybrid-rag-platform-qdrant-bge-m3-k3s-hetzner) serves it to every caller, and the `embeddings` namespace below is gone. On 29 November I took MOKS itself off mk4. What follows is the move as I made it on 19 November.
-:::
```

## /blog/lancedb-cloudflare-r2-seo-agent-admin-browser

File: `improvements/content/blog/lancedb-cloudflare-r2-seo-agent-admin-browser.mdx`  
Fix: 6, 13  
What changed: "What replaced LanceDB, and then pgvector" callout at the top (Qdrant cms_content in the rag namespace, per moks-cms D-119); the 26 November callout now says the index "then lived" in pgvector; seoTitle trimmed; seoDescription put in the past tense; shared-hybrid-rag post added first in related.
Front matter:

- **seoTitle**: was `LanceDB on Cloudflare R2: Embedded Vector Store, One Writer, Safe Admin Edits`  
  now: `LanceDB on Cloudflare R2 Next to pgvector (Retired)`
- **seoDescription**: was `How the jithendar.com seo-agent keeps LanceDB on Cloudflare R2 as a copy of its pgvector index, edits one row safely, and what drift and latency showed.`  
  now: `How the jithendar.com seo-agent kept LanceDB on Cloudflare R2 as a copy of its pgvector index, edited one row safely, and what drift and latency showed.`
- **related**: now `blog/shared-hybrid-rag-platform-qdrant-bge-m3-k3s-hetzner, blog/switch-embedding-model-bge-m3-seo-agent-jithendar-com, blog/rag-evaluation-ask-the-blog-jithendar-com, blog/crewai-flows-crews-jithendar-com-seo-agent`
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -3,0 +4,4 @@
+:::callout{type="info" title="What replaced LanceDB, and then pgvector"}
+LanceDB went on 26 November 2026, and since early December the article index isn't in pgvector either. It's the `cms_content` collection in Qdrant, in the `rag` namespace of my shared RAG platform, embedded with bge-m3 and BM25: [how that platform works](/blog/shared-hybrid-rag-platform-qdrant-bge-m3-k3s-hetzner). `/admin/article-index` now lists the posts in that collection and the sync jobs. The rest of this post is a record of the LanceDB copy.
+:::
+
@@ -7 +11 @@
-Two days after I wrote this, I took LanceDB out completely. The article index now lives only in pgvector, `/admin/lancedb` redirects to a read-only browser of the pgvector chunks at `/admin/article-index`, and seo-agent no longer gets R2 keys. The rest of this post is how the copy worked while it existed, including how it drifted.
+Two days after I wrote this, I took LanceDB out completely. The article index then lived only in pgvector, `/admin/lancedb` redirects to a read-only browser of the pgvector chunks at `/admin/article-index`, and seo-agent no longer gets R2 keys. The rest of this post is how the copy worked while it existed, including how it drifted.
```

## /blog/traefik-minikube-architecture-implementation

File: `improvements/content/blog/traefik-minikube-architecture-implementation.mdx`  
Fix: 6  
What changed: "What replaced Traefik" callout at the top (Istio ingress gateway since 8 November; Kong Gateway planned, not built); "Today a request takes this path" changed to past tense; istio-service-mesh post added first in related.
Front matter:

- **related**: now `blog/istio-service-mesh-minikube-features-setup-troubleshooting, blog/logging-tracing-observability-jithendar-com, blog/github-actions-authenticate-minikube`
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -3 +3,5 @@
-> **Retired.** This article describes `mk4` as it was on 5 and 6 November 2026: a Minikube profile on one Hetzner server, with Traefik as the only way in. Traefik was uninstalled on 8 November, when the Istio ingress gateway became the edge ([Istio as the only edge](/blog/istio-service-mesh-minikube-features-setup-troubleshooting)), and on 10 November mk4 moved to k3s on Hetzner Cloud: one control-plane node and three Arm workers behind a Hetzner load balancer. Today a request takes this path:
+:::callout{type="info" title="What replaced Traefik"}
+The Istio ingress gateway replaced Traefik as the cluster's edge on 8 November 2026: [how Istio works as the only edge](/blog/istio-service-mesh-minikube-features-setup-troubleshooting). It's still the edge today, on the k3s cluster at Contabo where the site now runs ([how that cluster was built](/blog/contabo-k3s-terraform-ansible-github-actions)). I've planned a move of the edge to Kong Gateway, but it isn't built: the site's traffic still goes through the Istio gateway.
+:::
+
+> **Retired.** This article describes `mk4` as it was on 5 and 6 November 2026: a Minikube profile on one Hetzner server, with Traefik as the only way in. Traefik was uninstalled on 8 November, when the Istio ingress gateway became the edge ([Istio as the only edge](/blog/istio-service-mesh-minikube-features-setup-troubleshooting)), and on 10 November mk4 moved to k3s on Hetzner Cloud: one control-plane node and three Arm workers behind a Hetzner load balancer. From then until the move to Contabo in early December, a request took this path:
```

## /blog/ansible-explained-roboshop-repository

File: `improvements/content/blog/ansible-explained-roboshop-repository.mdx`  
Fix: 7  
What changed: The ansible-pull command now clones https://github.com/mrjithendar/ansible.git instead of moks-tech/ansible.git. (The image alt text and the Todo still say moks-tech/ansible because they describe the image and the original source commit.)
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -280 +280 @@
-ansible-pull -U https://github.com/moks-tech/ansible.git -i localhost, \
+ansible-pull -U https://github.com/mrjithendar/ansible.git -i localhost, \
```

## /blog/cloudflare-turnstile-nextjs-bot-protection

File: `improvements/content/blog/cloudflare-turnstile-nextjs-bot-protection.mdx`  
Fix: 7, 15  
What changed: Link text github.com/moks-tech/moks-cms changed to github.com/mrjithendar/moks-cms (URL was already right; commit dc249e8 and its www/ folder exist); three related entries added.
Front matter:

- **related**: now `projects/nextjs-site-on-kubernetes, blog/deceptive-pages-safe-browsing-postmortem-jithendar-com, blog/how-i-built-jithendar-com, blog/learning-typescript-real-project-jithendar-com`
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -4 +4 @@
-It is written for developers integrating bot protection for the first time. You need a Cloudflare account to create a widget, and a Next.js App Router project; the code is from the `www/` folder of [github.com/moks-tech/moks-cms](https://github.com/mrjithendar/moks-cms) at commit `dc249e8` (Next.js 16.4, React 19.3, TypeScript 6.0, Better Auth 1.7.14). The Turnstile code was unchanged on 6 November 2026.
+It is written for developers integrating bot protection for the first time. You need a Cloudflare account to create a widget, and a Next.js App Router project; the code is from the `www/` folder of [github.com/mrjithendar/moks-cms](https://github.com/mrjithendar/moks-cms) at commit `dc249e8` (Next.js 16.4, React 19.3, TypeScript 6.0, Better Auth 1.7.14). The Turnstile code was unchanged on 6 November 2026.
```

## /blog/dependabot-setup-five-repositories

File: `improvements/content/blog/dependabot-setup-five-repositories.mdx`  
Fix: 7, 10  
What changed: "Update, December 2026" callout at the top with the new repo count, the renames and the Dependabot config count; "## Code" list link texts changed to the current mrjithendar repo names. Slug and title unchanged. The commit count is left as [YOUR NUMBER] (see notes).
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -1,0 +2,4 @@
+
+:::callout{type="info" title="Update, December 2026"}
+This post covers five repositories as they were on 9 November 2026. I now keep 13 public repositories under [github.com/mrjithendar](https://github.com/mrjithendar), and all five were renamed: `jithendar.com` is now `moks-cms` (the site's own content moved to a new `jithendar.com` repository), `moks` is `moks-sre-agent`, `roboshop-ai` is `roboshop-ai-app`, `tools` is `aws-infra`, and `kubernetes` is `k8s-deployments`. On 11 December 2026, 9 of the 13 have a `.github/dependabot.yml`; `ansible`, `aws-vpc`, `monitoring` and `jithendar.com` don't. Dependabot commits on their default branches since 15 October 2026, from git history: [YOUR NUMBER].
+:::
@@ -449,5 +453,5 @@
-- moks-cms (jithendar.com): [github.com/moks-tech/moks-cms](https://github.com/mrjithendar/moks-cms) (`.github/dependabot.yml`)
-- MOKS: [github.com/mrjithendar/moks-sre](https://github.com/mrjithendar/moks-sre-agent)
-- RoboShop AI: [github.com/mrjithendar/roboshop-ai](https://github.com/mrjithendar/roboshop-ai-app)
-- tools: [github.com/moks-tech/tools](https://github.com/mrjithendar/aws-infra)
-- kubernetes (formerly miniKube): [github.com/moks-tech/kubernetes](https://github.com/mrjithendar/k8s-deployments)
+- moks-cms (jithendar.com): [github.com/mrjithendar/moks-cms](https://github.com/mrjithendar/moks-cms) (`.github/dependabot.yml`)
+- MOKS: [github.com/mrjithendar/moks-sre-agent](https://github.com/mrjithendar/moks-sre-agent)
+- RoboShop AI: [github.com/mrjithendar/roboshop-ai-app](https://github.com/mrjithendar/roboshop-ai-app)
+- tools: [github.com/mrjithendar/aws-infra](https://github.com/mrjithendar/aws-infra)
+- kubernetes (formerly miniKube): [github.com/mrjithendar/k8s-deployments](https://github.com/mrjithendar/k8s-deployments)
```

## /blog/pytorch-onnx-reranker-seo-agent-ask-the-blog

File: `improvements/content/blog/pytorch-onnx-reranker-seo-agent-ask-the-blog.mdx`  
Fix: 8, 13  
What changed: Two code links now point at the same files in moks-cms (pinned commit c1064ee, under seo-agent/; contents match b69c3f5 apart from one docstring line, and RerankGate is still lines 85-172); "(archived)" added after the PR #31 link and the repo link, with a pointer to moks-cms; source title marked archived; "the k3s cluster that runs the site" changed to "that ran the site then"; seoTitle trimmed.
Front matter:

- **seoTitle**: was `PyTorch to ONNX: Adding a Cross-Encoder Reranker to a RAG Agent`  
  now: `PyTorch to ONNX: A Cross-Encoder Reranker for a RAG Agent`
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -6,3 +6,3 @@
-This article walks through what I built in [pull request #31](https://github.com/mrjithendar/moks-seo-agent/pull/31), merged on 22 November 2026. PyTorch downloads, exports and checks a cross-encoder reranker. ONNX Runtime runs the result inside the seo-agent, behind a gate and a settings switch. I'll cover the dependency setup, the export and verification script, how the reranker fits into search, the gate that keeps search working when the model doesn't, and what the evaluation measured, including the part that didn't go the way I hoped.
-
-Everything here is from commit `b69c3f5` of [moks-seo-agent](https://github.com/mrjithendar/moks-seo-agent), measurements on my laptop (an M3 Pro), two runs on GitHub's ARM runners, and read-only checks on mk4, the k3s cluster that runs the site, on 23 November.
+This article walks through what I built in [pull request #31](https://github.com/mrjithendar/moks-seo-agent/pull/31) (archived), merged on 22 November 2026. PyTorch downloads, exports and checks a cross-encoder reranker. ONNX Runtime runs the result inside the seo-agent, behind a gate and a settings switch. I'll cover the dependency setup, the export and verification script, how the reranker fits into search, the gate that keeps search working when the model doesn't, and what the evaluation measured, including the part that didn't go the way I hoped.
+
+Everything here is from commit `b69c3f5` of [moks-seo-agent](https://github.com/mrjithendar/moks-seo-agent) (archived; the code moved back into [moks-cms](https://github.com/mrjithendar/moks-cms) under `seo-agent/` on 26 November 2026), measurements on my laptop (an M3 Pro), two runs on GitHub's ARM runners, and read-only checks on mk4, the k3s cluster that ran the site then, on 23 November.
@@ -125 +125 @@
-[`scripts/reranker_model.py`](https://github.com/mrjithendar/moks-seo-agent/blob/b69c3f584ad27126939b051deff80bfed26f0d21/scripts/reranker_model.py) is the only code that imports torch. The scripts folder is in `.dockerignore`, so it never reaches the image either.
+[`scripts/reranker_model.py`](https://github.com/mrjithendar/moks-cms/blob/c1064ee10242e4363109dd6754e946fe6d35153f/seo-agent/scripts/reranker_model.py) is the only code that imports torch. The scripts folder is in `.dockerignore`, so it never reaches the image either.
@@ -231 +231 @@
-An optional model in the request path needs to fail quietly. [`RerankGate`](https://github.com/mrjithendar/moks-seo-agent/blob/b69c3f584ad27126939b051deff80bfed26f0d21/app/reranker.py#L85-L172) decides, for each search, whether the reranker runs. If it doesn't, the gate says why:
+An optional model in the request path needs to fail quietly. [`RerankGate`](https://github.com/mrjithendar/moks-cms/blob/c1064ee10242e4363109dd6754e946fe6d35153f/seo-agent/app/reranker.py#L85-L172) decides, for each search, whether the reranker runs. If it doesn't, the gate says why:
```

## /blog/rag-eval-yaml-question-set-ask-the-blog

File: `improvements/content/blog/rag-eval-yaml-question-set-ask-the-blog.mdx`  
Fix: 8, 13  
What changed: "(archived; the same file is now seo-agent/app/data/rag_eval.yaml in moks-cms)" with a link added after the moks-seo-agent mention (the file is byte-identical, 542 lines); seoTitle trimmed.
Front matter:

- **seoTitle**: was `rag_eval.yaml Explained: Building a RAG Evaluation Question Set`  
  now: `rag_eval.yaml Explained: A RAG Evaluation Question Set`
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -6 +6 @@
-This post goes one level down, into the file all of that depends on: `app/data/rag_eval.yaml` in the `moks-seo-agent` repository. It's 542 lines of YAML, and every number the evaluation reports comes from it. I'll go through every field, show how the code scores each one, and then share what the first complete run with the production embedding model found when I ran all 95 questions on 22 November 2026.
+This post goes one level down, into the file all of that depends on: `app/data/rag_eval.yaml` in the `moks-seo-agent` repository (archived; the same file is now [`seo-agent/app/data/rag_eval.yaml`](https://github.com/mrjithendar/moks-cms/blob/c1064ee10242e4363109dd6754e946fe6d35153f/seo-agent/app/data/rag_eval.yaml) in moks-cms). It's 542 lines of YAML, and every number the evaluation reports comes from it. I'll go through every field, show how the code scores each one, and then share what the first complete run with the production embedding model found when I ran all 95 questions on 22 November 2026.
```

## /blog/lets-encrypt-k3s-cert-manager-automatic-renewal

File: `improvements/content/blog/lets-encrypt-k3s-cert-manager-automatic-renewal.mdx`  
Fix: 9  
What changed: Whole file replaced by the refreshed draft from jithendar-articles (new title, description, seoTitle, seoDescription, first paragraphs, update callout, FAQ). On top of the draft: description trimmed to 158 characters; the "in short" section split under two question headings, "### How does Let's Encrypt SSL work?" (now ending with a link to /blog/lets-encrypt-ssl-explained-acme-challenges-renewal) and "### How does cert-manager renew a certificate?"; the two [ASK JITHENDAR: ...] blanks renamed [YOUR DETAIL: ...]. Slug and status (draft) unchanged.
Front matter:

- **title**: was `Let's Encrypt on k3s: How cert-manager Renews My Wildcard Certificate Automatically`  
  now: `k3s cert-manager Wildcard Certificate with Cloudflare DNS-01: Let's Encrypt That Renews Itself`
- **description**: was `How my k3s cluster gets a Let's Encrypt wildcard certificate with cert-manager and Cloudflare DNS-01, and how it renews with no manual step.`  
  now: `A wildcard Let's Encrypt certificate on k3s with cert-manager and Cloudflare DNS-01: how Let's Encrypt works, the exact setup, and how renewal runs by itself.`
- **seoTitle**: was `Let's Encrypt on k3s with cert-manager: Auto Renewal`  
  now: `k3s cert-manager Wildcard Cert with Cloudflare DNS-01`
- **seoDescription**: was `A real k3s setup: cert-manager, a Cloudflare DNS-01 ClusterIssuer, a wildcard certificate on an Istio gateway, and how renewal runs with no manual step.`  
  now: `Wildcard TLS on k3s: cert-manager, a Cloudflare DNS-01 ClusterIssuer and Let's Encrypt, how ACME issuance works, and how renewal runs by itself.`
Body: replace the whole body with the body of the improvements file (it is the refreshed draft plus the edits above). The new question sections, verbatim:
```markdown
### How does Let's Encrypt SSL work?

**Let's Encrypt** is a free certificate authority. It signs a certificate for a domain only after you prove you control that domain, and the whole exchange is automated by a protocol called **ACME**:

1. Your ACME client (here, cert-manager) has an account with Let's Encrypt, which is just a key pair.
2. The client creates an **order** for the names it wants, for example `jithendar.com` and `*.jithendar.com`.
3. Let's Encrypt answers with a **challenge** per name. For HTTP-01 you serve a token at `http://<name>/.well-known/acme-challenge/`. For DNS-01 you publish the token in a TXT record at `_acme-challenge.<name>`.
4. Let's Encrypt checks the token from the internet. When it matches, the name is validated.
5. The client sends a CSR (certificate signing request) with a public key, and Let's Encrypt returns the signed certificate.

Wildcard names can only be proved with DNS-01, which is why this setup uses the Cloudflare API. Certificates are short-lived on purpose: 90 days today, getting shorter, so renewal has to be automatic. For the longer version, with ACME accounts, every challenge type, rate limits and the move to 45-day certificates, read [Let's Encrypt SSL explained](/blog/lets-encrypt-ssl-explained-acme-challenges-renewal).

### How does cert-manager renew a certificate?

**cert-manager** runs that exchange inside Kubernetes. You declare a `Certificate` (which names, which issuer, which Secret) and a controller keeps the Secret valid:

- After each issuance it reads the certificate's real expiry and sets a renewal time. With no `renewBefore` set, that is two thirds of the way through the lifetime, so day 60 of a 90-day certificate.
- At that time it creates a new key, a `CertificateRequest`, an ACME `Order` and a `Challenge`, writes the TXT record, waits for Let's Encrypt to validate, and stores the new certificate in the same Secret.
- Anything that reads the Secret (here, the Istio gateway) picks up the new certificate without a restart.
- If a renewal fails, the old certificate still has about a month left, and cert-manager retries with a growing delay.
```

## /blog/moks-sre-github-actions-ci-cd-pipeline

File: `improvements/content/blog/moks-sre-github-actions-ci-cd-pipeline.mdx`  
Fix: 11, 13  
What changed: New section "## How it runs in practice" before "## What broke on master" with the 316 / 41% / 9.6-minute figures and two [YOUR DETAIL] blanks; seoTitle trimmed to 60.
Front matter:

- **seoTitle**: was `GitHub Actions CI/CD Explained: needs Graph and Real Run Times`  
  now: `GitHub Actions CI/CD Explained: Job Graph and Real Run Times`
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -220,0 +221,14 @@
+## How it runs in practice
+
+The timings above come from 22 runs on `master` in November. For a longer view, I read the workflow's run history from the GitHub Actions API on 11 December 2026:
+
+| | |
+|---|---|
+| CI runs | 316 |
+| Runs that succeeded | 41% |
+| Median run time | 9.6 minutes |
+
+These runs cover more than the 22 on `master` above, so the success rate isn't the same measure as the 14 green runs out of 22 there. [YOUR DETAIL: say which branches, pull requests and dates the 316 runs cover]
+
+What fails most: [YOUR DETAIL: what fails most, by job and step, and whether it's the code or the pipeline]
+
```

## /blog/switch-embedding-model-bge-m3-seo-agent-jithendar-com

File: `improvements/content/blog/switch-embedding-model-bge-m3-seo-agent-jithendar-com.mdx`  
Fix: 12, 13  
What changed: New section "## How eight embedding setups compared on SRE documents" before "## What I'd tell myself before starting", with the table from moks-sre-agent docs/benchmarks/embeddings-2026-11-20/report.md (only numbers in that file), the dataset and machine caveats, and four observations read from the report's bootstrap table; source added; seoTitle trimmed.
Front matter:

- **seoTitle**: was `Switching Embedding Models in Production: bge-small to bge-m3`  
  now: `Changing Embedding Models in Production: bge-small to bge-m3`
- **source added**: MOKS embedding benchmark, 20 November 2026 (report.md) (https://github.com/mrjithendar/moks-sre-agent/blob/0ef46241fa22e01bc6ffd59f04a1aae7cac6b94e/docs/benchmarks/embeddings-2026-11-20/report.md)
Body changes (lines starting with - are removed, + are the new text, verbatim):

```diff
@@ -238,0 +239,29 @@
+## How eight embedding setups compared on SRE documents
+
+There are numbers from the other side of the cluster too. On 20 November 2026, the day after I prepared this change, MOKS, my SRE portal, benchmarked eight embedding setups against keyword search alone: five models, three of them also without their query instruction or prefixes. The results are in [`docs/benchmarks/embeddings-2026-11-20/report.md`](https://github.com/mrjithendar/moks-sre-agent/blob/0ef46241fa22e01bc6ffd59f04a1aae7cac6b94e/docs/benchmarks/embeddings-2026-11-20/report.md) in moks-sre-agent.
+
+Three things to know before reading the table. The dataset is **81 synthetic SRE documents and 85 questions** with graded relevance, not this site's articles, so it says nothing directly about Ask the Blog. It ran on an **arm64 Mac** (macOS) with 4 torch threads per model, so the latency and memory columns are relative to that machine. And every model, bge-m3 included, ran in torch through sentence-transformers, not through Ollama as bge-m3 is served in the cluster: its quality numbers are comparable, its speed and memory aren't.
+
+| Model | Dims | nDCG@10 hybrid | nDCG@10 vector only | Recall@5 hybrid | Query p50 (ms) | Chunks/s | Peak RSS (MB) |
+|---|---|---|---|---|---|---|---|
+| keyword only (no model) | - | 0.885 | - | 0.859 | - | - | - |
+| all-MiniLM-L6-v2 | 384 | 0.921 | 0.890 | 0.893 | 3.1 | 120.12 | 818.8 |
+| bge-small-en-v1.5 | 384 | 0.921 | 0.896 | 0.875 | 6.0 | 32.99 | 911.9 |
+| bge-small-en-v1.5 (no instruction) | 384 | 0.924 | 0.883 | 0.877 | 6.3 | 31.86 | 863.4 |
+| bge-base-en-v1.5 | 768 | 0.920 | 0.915 | 0.885 | 16.4 | 12.66 | 1722.5 |
+| bge-base-en-v1.5 (no instruction) | 768 | 0.920 | 0.887 | 0.879 | 16.2 | 13.01 | 1441.2 |
+| e5-base-v2 | 768 | 0.919 | 0.902 | 0.880 | 15.5 | 12.58 | 1829.6 |
+| e5-base-v2 (no prefixes) | 768 | 0.922 | 0.911 | 0.882 | 15.8 | 12.86 | 1570.2 |
+| bge-m3 | 1024 | 0.923 | 0.927 | 0.879 | 53.7 | 3.64 | 2734.1 |
+
+"Hybrid" is keyword, exact identifiers and vectors fused, the way MOKS searches. Chunks/s is embedding throughput for 1,300-character chunks.
+
+What I read from it:
+
+- **Any model beat keyword search alone.** Every setup added 0.034 to 0.039 nDCG@10 in hybrid search, and the report's paired bootstrap (10,000 samples, 95% interval) marks every one of those gains as significant.
+- **In hybrid search, the model barely mattered.** No setup was significantly different from bge-m3: every interval includes zero.
+- **Vector-only search is where bge-m3 pulled ahead**, at 0.927. Three setups were significantly behind it there: all-MiniLM-L6-v2 and the two bge models without their query instruction.
+- **bge-m3 is the expensive one.** On that Mac it took 53.7 ms per query against bge-small's 6.0, embedded 3.64 chunks a second against 32.99, and peaked at about three times the memory.
+
+So the benchmark doesn't make bge-m3 a free upgrade. It's a bigger, slower model that pays off where vectors carry more of the search. The Ask floor in Step 4 is still measured on this site's own questions: this benchmark can't stand in for that.
+
```

## /blog/deceptive-pages-safe-browsing-postmortem-jithendar-com

File: `improvements/content/blog/deceptive-pages-safe-browsing-postmortem-jithendar-com.mdx`  
Fix: 13  
What changed: seoTitle trimmed.
Front matter:

- **seoTitle**: was `Google Safe Browsing Deceptive Pages on a Self-Hosted Blog: Postmortem`  
  now: `Google Safe Browsing Deceptive Pages: A Blog Postmortem`

## /blog/k3s-restart-loop-gatekeeper-validatingadmissionpolicy-postmortem

File: `improvements/content/blog/k3s-restart-loop-gatekeeper-validatingadmissionpolicy-postmortem.mdx`  
Fix: 13  
What changed: seoTitle trimmed.
Front matter:

- **seoTitle**: was `k3s Restart Loop from Gatekeeper ValidatingAdmissionPolicy: Postmortem`  
  now: `k3s Restart Loop from Gatekeeper ValidatingAdmissionPolicy`

## /blog/keda-autoscaling-requests-per-second-jithendar-com

File: `improvements/content/blog/keda-autoscaling-requests-per-second-jithendar-com.mdx`  
Fix: 13  
What changed: seoTitle trimmed.
Front matter:

- **seoTitle**: was `KEDA Autoscaling on Requests per Second: Prometheus, Istio and the HPA on k3s`  
  now: `KEDA Autoscaling on Requests per Second with Prometheus`

## /blog/kubernetes-node-out-of-memory-postmortem-mk4

File: `improvements/content/blog/kubernetes-node-out-of-memory-postmortem-mk4.mdx`  
Fix: 13  
What changed: seoTitle trimmed.
Front matter:

- **seoTitle**: was `Kubernetes Node Out of Memory After a Rollout Restart: Postmortem`  
  now: `Kubernetes Node Out of Memory After a Rollout Restart`

## /blog/public-grafana-read-only-dashboards-k3s-cloudflare

File: `improvements/content/blog/public-grafana-read-only-dashboards-k3s-cloudflare.mdx`  
Fix: 13  
What changed: seoTitle trimmed.
Front matter:

- **seoTitle**: was `Public Read-Only Grafana: Anonymous Access, Cloudflare and Dashboards as Code`  
  now: `Public Read-Only Grafana: Anonymous Access and Cloudflare`

## /blog/deploy-roboshop-ai-amazon-eks

File: `improvements/content/blog/deploy-roboshop-ai-amazon-eks.mdx`  
Fix: 14  
What changed: seoDescription added.
Front matter:

- **seoDescription**: was `None`  
  now: `Deploy a microservices app on Amazon EKS: Terraform, a remote Argo CD hub, an NLB in front of Istio, a safe mesh rollout, failure modes and teardown.`

## /blog/four-ai-systems-one-cluster

File: `improvements/content/blog/four-ai-systems-one-cluster.mdx`  
Fix: 14  
What changed: seoDescription added.
Front matter:

- **seoDescription**: was `None`  
  now: `Four AI systems on one k3s cluster: an SRE agent, an AI gateway, an MCP server and a shopping agent, with scope, auth, budgets and side effects in code.`

## /blog/langchain-vs-langgraph-sre-agent-moks

File: `improvements/content/blog/langchain-vs-langgraph-sre-agent-moks.mdx`  
Fix: 14, 15  
What changed: seoDescription added; three related entries added.
Front matter:

- **seoDescription**: was `None`  
  now: `LangChain vs LangGraph in a real SRE agent: LangGraph runs the investigation loop, langchain-core the thin adapters. Code, a traced run and known gaps.`
- **related**: now `blog/moks-rag-and-skills-design, blog/crewai-moks-sre-agent-kubernetes-investigation-crew, blog/roboshop-ai-shopping-agent, blog/loop-engineering-langchain-deep-agents-course-notes`

## /blog/roboshop-ai-eks-system-design

File: `improvements/content/blog/roboshop-ai-eks-system-design.mdx`  
Fix: 14  
What changed: seoDescription added.
Front matter:

- **seoDescription**: was `None`  
  now: `RoboShop AI's system design on Amazon EKS: NLB and Istio ingress, mesh authorization, Gatekeeper policies, KEDA and Karpenter scaling, and telemetry.`

## /blog/roboshop-ai-microservices-architecture

File: `improvements/content/blog/roboshop-ai-microservices-architecture.mdx`  
Fix: 14, 15  
What changed: seoDescription added; two related entries added.
Front matter:

- **seoDescription**: was `None`  
  now: `RoboShop AI's microservices on Kubernetes: storefront, gateway, AI assistant and data services, how it ships to k3s, and its EKS-ready design.`
- **related**: now `projects/roboshop-ai, blog/roboshop-ai-microservices, blog/roboshop-ai-architecture, blog/github-actions-authenticate-minikube`

## /blog/roboshop-ai-microservices

File: `improvements/content/blog/roboshop-ai-microservices.mdx`  
Fix: 14  
What changed: seoDescription added.
Front matter:

- **seoDescription**: was `None`  
  now: `RoboShop AI microservices architecture: service boundaries, three real request flows, what each split buys and costs, and when a monolith is simpler.`

## /blog/top-100-ai-startups-india-2026

File: `improvements/content/blog/top-100-ai-startups-india-2026.mdx`  
Fix: 14, 15  
What changed: seoDescription added; related block added (it had none).
Front matter:

- **seoDescription**: was `None`  
  now: `100 Indian AI startups to watch in 2026, from Sarvam and Neysa to voice agents, AI infrastructure, healthcare and robotics, each in one line.`
- **related**: now `blog/four-ai-systems-one-cluster, blog/llmops-mlops-a-practical-guide-for-ml-platform-engineers-tq8j, blog/multi-ai-agent-systems-with-crewai-course-notes`

## /blog/github-actions-authenticate-minikube

File: `improvements/content/blog/github-actions-authenticate-minikube.mdx`  
Fix: 15  
What changed: Three related entries added (it had only the retired Traefik post).
Front matter:

- **related**: now `blog/github-actions-k3s-ssh-tunnel-serviceaccount-rbac, blog/github-actions-runners-k3s-arc-terraform, blog/contabo-k3s-terraform-ansible-github-actions, blog/traefik-minikube-architecture-implementation`

## /blog/kubernetes-history-origins-evolution-milestones

File: `improvements/content/blog/kubernetes-history-origins-evolution-milestones.mdx`  
Fix: 15  
What changed: Three related entries added (it had only the retired Traefik post).
Front matter:

- **related**: now `blog/15-essential-kubernetes-tools-devops-engineers-2026-part-1, blog/system-design-evolution-1990s-to-microservices, blog/system-design-evolution-cloud-native-ai-2026, blog/traefik-minikube-architecture-implementation`

## /blog/learning-terraform-real-project-tools-repository

File: `improvements/content/blog/learning-terraform-real-project-tools-repository.mdx`  
Fix: 15  
What changed: Two related entries added.
Front matter:

- **related**: now `projects/roboshop-ai, blog/deploy-roboshop-ai-amazon-eks, blog/aws-vpc-explained-guided-tour, blog/ansible-explained-roboshop-repository`

## /blog/learning-typescript-real-project-jithendar-com

File: `improvements/content/blog/learning-typescript-real-project-jithendar-com.mdx`  
Fix: 15  
What changed: Three related entries added.
Front matter:

- **related**: now `projects/nextjs-site-on-kubernetes, blog/typescript-advantages-over-python-and-go, blog/python-vs-typescript, blog/how-i-built-jithendar-com`

## /projects/nextjs-site-on-kubernetes

File: `improvements/content/projects/nextjs-site-on-kubernetes.mdx`  
Fix: 15  
What changed: Three related entries added; seoDescription added (it had none, and the validator flags it).
Front matter:

- **seoDescription**: was `None`  
  now: `How this site runs after a WordPress compromise: self-hosted Next.js on k3s with PostgreSQL and Cloudflare R2, the release path and its failure modes.`
- **related**: now `projects/roboshop-ai, blog/how-i-built-jithendar-com, blog/ssg-isr-nextjs-jithendar-com, blog/caching-isr-ssg-image-optimisation-nextjs`
