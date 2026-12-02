---
crew: series
key: landscape
agent: strategist
label: Landscape
expected_output: "Notes in Markdown: this site's articles on the topic (path, what each covers), Search Console queries with their numbers grouped by the question behind them, and the gaps."
context: []
---

Map the ground for a series on the topic in the inputs block.
1. vector_search with several short queries for the topic and its sub-topics; read_article for the closest matches. List this site's articles with their paths and one line each on what they cover and how deeply.
2. gsc_queries_for_topic for the topic and its main sub-topics. List the queries with clicks, impressions and position exactly as returned, grouped by the question behind them.
3. Gaps: questions the queries ask that no article answers well, and sub-topics with no coverage.
Report only what the tools returned; when a tool returns nothing for a query, say so.
