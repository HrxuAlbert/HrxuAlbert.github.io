# Haoran Xu — academic homepage and Writing

Personal site at <https://hrxualbert.github.io/>. GitHub Pages builds the
repository root on `main` with Jekyll. The homepage keeps the academic profile,
research, publications, projects and background together. Writing is a personal
archive open to any subject. The homepage links to the newest post and lists
the latest three.

## Writing

`/writing/` lists all published posts, newest first and grouped by year.
Each filter is a static page with its own URL. Navigation and the archive work
without JavaScript. The introduction is `writing_intro` in `_config.yml`.

| Form in Markdown | Archive | Reading experience |
| --- | --- | --- |
| `Research Note` | `/writing/research-notes/` | Optional maths, figures, code, linked resources, collapsible citation with BibTeX and the Research Disclaimer |
| `Essay` | `/writing/essays/` | Left-aligned serif title, prose, optional images, references and footnotes |
| `Short Note` | `/writing/short-notes/` | Title, date and as little as one sentence, without a deck |

All three use `_posts/`, `_layouts/note.html`, `_includes/post-list.html`
and the shared styles in `assets/site.css` and `assets/notes.css`.
`_layouts/archive.html` reads the four pages in `writing/` to build the filters.
`_layouts/default.html` supplies the document shell, navigation and footer.
The footer links to `/copyright/`. The research notice is shared between
research notes and the reuse policy through `_includes/research-disclaimer.html`.

### Permanent links and subscriptions

- New posts live at `/writing/<slug>/`, regardless of form, topic or language.
  Keep the filename when revising a post. The title can change.
- The first research note keeps `/notes/choice-and-review/` through a scoped
  default in `_config.yml`. Preserve that filename, URL, RSS identifier and
  the interactive assets in `assets/choice-and-review/`.
- The old `/notes/` page points to `/writing/` with a canonical URL, immediate
  HTML refresh and ordinary link. The original `/#research-notes` anchor works.
- `/writing/feed.xml` includes every form. `/notes/feed.xml` continues to carry
  research notes only. Both use `_layouts/feed.xml` for the latest 20 entries
  in each scope and use canonical URLs as RSS identifiers.

## Preview locally

Use Ruby and Bundler. The Gemfile pins Jekyll 3.10.0 and related components.
The site uses the built-in GitHub Pages build with no custom plugins.

```bash
bundle install
bundle exec jekyll serve --host 127.0.0.1
```

Open <http://127.0.0.1:4000/> and <http://127.0.0.1:4000/writing/>.
Restart after changing `_config.yml`. If using a static file server, build
first and serve only `_site/`. Never serve the repository or a private vault.

## Write and review one post

1. Write privately in Markdown, for example in a separate Obsidian vault.
   The three blank starting points are
   [Research Note](_drafts/research-note-template.md),
   [Essay](_drafts/essay-template.md) and
   [Short Note](_drafts/short-note-template.md).
   Copy one outside the checkout. Keep `published: false` on the private draft.
2. Choose a title and a unique slug made of lowercase ASCII letters, digits
   and single hyphens. The slugs `research-notes`, `essays` and `short-notes`
   belong to the archive. Keep a separate slug for each language version.
3. Review the text, sources and every image. Turn private links into ordinary
   Markdown, remove private fields, editor comments and template prompts, and
   export only the approved copy to `_posts/YYYY-MM-DD-slug.md`. Remove
   `published: false` from that copy. The date comes from the filename
   (Europe/London). If supplied, `date` must match it. Future dates are rejected.
4. Check the local preview, run the tests below and review the exact file
   list including untracked files. Push only with the author's approval.
   Pushing to a public branch exposes the source immediately. After review
   and merge into `main`, GitHub Pages rebuilds the site and both feeds.

A complete short post can be as small as this example.

```markdown
---
layout: note
title: "短记标题"
type: "Short Note"
lang: zh-Hans
---

一句话也可以成篇。
```

Choose the main language with `lang` (`en`, `zh`, `zh-Hans` or `zh-Hant`).
The site navigation stays in English. Mixed writing can use
`<span lang="en">…</span>` or `<span lang="zh">…</span>` for a language
change. If a translation exists, set the same `translation_key` such as
`margin-notes` in both posts and give each a different language. Published
versions link to each other automatically. A single version can stand alone.

The defaults are `layout: note`, `type: Research Note` and `lang: en`.
A title and body are sufficient. There is no minimum length or required topic.

| Optional field | Effect |
| --- | --- |
| `description` | A short introduction in lists, feeds and sharing metadata. Without it, feeds and sharing metadata fall back to the opening or title, and lists stay compact. |
| `show_deck` | Use `false` to omit the introduction below the title. Short notes always omit it. |
| `updated` | Date of a substantive revision, in YYYY-MM-DD format. |
| `math` | Use `true` to load KaTeX on this article. |
| `toc` | Research notes offer a collapsible contents list with three or more level-two headings. Use `true` to opt in with one or more sections on any post or `false` to opt out. |
| `paper_url`, `code_url`, `data_url` | Public HTTPS links to related resources. |
| `image`, `image_alt` | A share image such as `/assets/notes/your-slug/cover.png` and its description. Link previews otherwise use the profile photo. |
| `tags` | A legacy list of strings. Tags are optional and hidden from the reading interface. |

English research notes show an estimate at 220 words per minute. The
citation includes the original year and permanent link. The reference and
BibTeX remain readable without the copy and download controls.

### Privacy

Keep private drafts, source data, unreviewed attachments and editor settings
outside this public repository. `published: false`, `_drafts/` and future dates
affect rendering only. Committed files are public on GitHub and static assets
can be served even when a post is hidden. Only the three blank templates
belong in `_drafts/`. Never sync a vault into this checkout. Check the rights
to publish quotations, images and collaborators' material.

## Figures, code, tables, and mathematics

The layout supplies the title. If sections are useful, start with `##`.
Footnotes use Kramdown syntax such as `text[^1]` with a separate
`[^1]: Source or comment.` paragraph below.

Paragraphs and captions use a reading column up to 620 px wide. Figures and
multi-column tables can extend to 824 px. Use ordinary Markdown for headings,
lists, blockquotes, tables, links and fenced code blocks. Wide tables and
code blocks scroll independently and are keyboard-accessible.

Store public images under `assets/notes/your-slug/`. Reference every file from
the corresponding article or share image. Use simple filenames with letters,
digits, hyphens or underscores and a lowercase image extension.

```liquid
![A meaningful description]({{ '/assets/notes/your-slug/figure.png' | relative_url }})
```

For a numbered caption, add a separate italic paragraph immediately below
a standalone Markdown image or table. Begin it with `Figure 1.`, `Table 1.`, `图 1.` or `表 1.`
and use the appropriate number. With JavaScript enabled, the page groups the
caption and its image or table in a figure. Both remain readable without it.

```markdown
![A meaningful description](/assets/notes/your-slug/figure.png)

*Figure 1. Identify the comparison, the units and the relevant conditions.*
```

Semantic HTML also supports relative URL filters.

```html
<figure>
  <img src="{{ '/assets/notes/your-slug/figure.png' | relative_url }}"
       alt="Describe the figure and its key information">
  <figcaption>Figure 1. Explain what is measured and any relevant limitations.</figcaption>
</figure>
```

Set `math: true` for LaTeX. Kramdown accepts `$$ ... $$` inline within a
paragraph, or on separate lines for a display equation.

```text
Inline: $$p(y \mid e)$$.

$$
\hat{y} = \arg\max_y p(y \mid e)
$$
```

Math uses KaTeX 0.19.1 from jsDelivr with integrity checks. If blocked, the source
notation remains visible. Code blocks are excluded from math rendering.
When showing literal Liquid syntax in articles, wrap it in Liquid `raw` /
`endraw` tags so Jekyll does not evaluate it.

## Validate and troubleshoot

```bash
bundle exec jekyll build --strict_front_matter
python3 scripts/check_site.py
git diff --check
```

The checks use Python 3, Ruby and the installed bundle. The source check
validates dates, URLs, metadata and figure paths. The rendering check
builds the real site, then builds a temporary copy with test-only posts to check
the three forms, year grouping, latest-post links, language pairs, stable URLs,
both RSS feeds, citations, images, Markdown features and draft isolation.
External sources and permissions still need human review. Fixtures never enter the
real `_posts` directory. It also checks that the profile photo survives the
build byte-for-byte and that the retired learning-contributions directory is
absent from both the source tree and built output.

If Pages fails, inspect the repository's Pages build/deployment logs. Confirm
the publishing source remains `main` at `/`, `.nojekyll` has not been added,
YAML front matter is valid, and required gems match the lockfile. Do not add
custom plugins or a new deployment workflow to fix a content error. To clear
stale local output, run `bundle exec jekyll clean`, then rebuild. Check nested
asset URLs for missing `relative_url` and file-name case mismatches. An unchanged
page may also be browser-cached. Wait for the deployment to complete and reload.
