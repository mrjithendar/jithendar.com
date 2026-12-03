---
crew: editorial
key: seo
agent: seo_editor
label: SEO metadata
expected_output: One JSON object with title, slug_suggestion, meta_description, sources and internal_links (no body, no outline, no fact_check_flags).
variables: []
contract: Then the brief and any feedback. The answer is parsed as SeoMetadata (title, slug, meta description, sources, internal links).
output_editable: true
---

Produce the article's search metadata as JSON matching the schema: title (≤ 60 chars), slug_suggestion, meta_description (120–155 chars), sources (only official URLs retrieved during research), and internal_links (≤ 3, only existing site paths whose anchor wording already appears in the body; 3 is a cap, not a quota). Use gsc_queries_for_topic if helpful. Do NOT include the article body, outline, or fact_check_flags (outline is derived from the reviewed body's H2s and flags come from the technical review).
