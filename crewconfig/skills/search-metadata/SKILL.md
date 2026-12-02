---
name: search-metadata
description: "Titles, meta descriptions, slugs and headings that match search intent without clickbait."
agents:
  - editorial.seo_editor
  - news.seo_editor
  - article_packaging.packager
tags: []
enabled: true
builtin: true
---

- Title: the main query, or its closest natural phrasing, near the start, plus the specific outcome or angle. No teasers, no capitals for emphasis, no year unless the content is tied to a version or a year.
- Meta description: what the reader gets and one concrete detail from the article (a version, a command, a number). It must not promise anything the body does not deliver.
- Slug: short, lowercase, the topic's key words only; no dates and no stop words.
- Headings: descriptive, so the outline alone tells a reader what each section answers; questions where readers search in questions.
- Internal links: only where the linked article is the natural next read, with an anchor that names what the reader will find there.
