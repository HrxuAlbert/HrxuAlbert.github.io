# Haoran Xu — academic homepage

Personal academic website at <https://hrxualbert.github.io/>. GitHub Pages
builds **`main`, repository root** with its existing Jekyll branch build.
No new deployment workflow, frontend framework, or backend is required.

## Architecture

```text
index.html                  Homepage with Liquid-powered latest notes
_config.yml                 Site settings and /notes/:title/ permalinks
_layouts/default.html       Shared document shell
_layouts/note.html          Markdown article layout
_includes/                  Navigation, footer, shared post listing
_posts/                     Published YYYY-MM-DD-slug.md files
_drafts/                    Public, empty Markdown template
notes/index.html            Automatic notes index
notes/feed.xml              RSS 2.0 summaries for the latest 20 notes
copyright/index.html        Copyright, reuse, contact details and research disclaimer
assets/site.css             Shared visual design and homepage styles
assets/notes.css            Article typography, code, figures, tables
assets/notes.js             Contents, BibTeX controls, scrolling and math
assets/profile.jpg          Existing profile photograph
scripts/check_notes.rb      Article metadata and image checks
scripts/check_site.py       Build and publishing-workflow checks
```

Both lists use `site.posts`, newest first. The homepage links to the newest
note below the profile and lists the latest three under Research Notes.
The index shows all published notes. When no notes are published, the
profile link disappears and both lists show an introductory message.

The site footer links to `/copyright/`. The archive links directly to the
research disclaimer. Each note shows its original publication year below
the citation, alongside the same disclaimer used on the copyright page.
Edit `_includes/research-disclaimer.html` to keep the two copies in sync.
Identify any separate licence or credit next to the material it covers.

The Gemfile pins Jekyll 3.10.0, Kramdown, its GFM parser, Liquid, and Rouge to
the [GitHub Pages core versions](https://pages.github.com/versions/). WEBrick
supports local preview. No custom Jekyll plugins are used. KaTeX 0.19.1 is
loaded from jsDelivr with integrity checks **only on articles with `math: true`**.
The homepage and notes index need no JavaScript or external fonts.
`assets/site.css` defines the shared warm background, link colours and
typefaces. Headings and metadata use a system sans serif. Reading passages
use a serif face. Article-specific layout rules live in `assets/notes.css`.

## Preview locally

Use Ruby (preferably a maintained Ruby 3.3 installation) and Bundler:

```bash
bundle install
bundle exec jekyll serve --host 127.0.0.1
```

Open <http://127.0.0.1:4000/> and <http://127.0.0.1:4000/notes/>. Jekyll rebuilds
when source files change; restart after changing `_config.yml`. Opening the
source `index.html` directly or serving the repository with a plain file server
will not process Liquid or Markdown. Only serve `_site` if using a static server.

## Publish one Markdown article

1. Write outside this public checkout. You can copy the blank
   `_drafts/research-note-template.md` to a private folder.
2. Review the wording, citations and permission to share each figure. Remove
   editing prompts, private comments and the local `published: false` flag from
   the approved copy. Save it as `_posts/YYYY-MM-DD-your-slug.md`.
3. Check the local preview and run the validation commands below. Review exactly
   which paths and changes will be included, including new images.
4. Push only approved changes to a feature branch. The source becomes public
   at that point. After PR review and merge into `main`, Pages builds the site,
   homepage list, archive and feed automatically.

```yaml
---
layout: note
title: "Your article title"
date: 2026-11-16
type: "Experiment Note"
tags:
  - agent-evaluation
description: "The question and scope of this note."
math: false
---
```

Type defaults to `Research Note`. Other labels include Experiment Note, Negative
Result, Paper Commentary, Research Perspective, Reproducibility Note and
Research Reflection. A short `description` appears under the title, in both
listings, in the RSS feed and in shared links.

| Optional field | Purpose |
| --- | --- |
| `show_deck` | Set to `false` to keep the description in listings, RSS and sharing metadata without repeating the opening under the title. |
| `updated` | A substantive revision date in YYYY-MM-DD format. Keep the original date and filename. |
| `paper_url`, `code_url`, `data_url` | Public HTTPS links shown below the introduction. Omit unused fields. |
| `image`, `image_alt` | An approved image such as `/assets/notes/your-slug/cover.png` and its alt text for Open Graph. The default is the public profile photo. |
| `toc` | The page offers a collapsible list of section links for three or more level-two headings. Use `true` to include shorter notes or `false` to disable it. |
| `math`, `tags` | Enable KaTeX with `math: true` and list topics as YAML strings. |

Reading time uses roughly 220 English words per minute. The citation section
includes plain text and BibTeX with the original year and canonical URL. Copy
and download controls work in the browser. The underlying citation is also
readable without JavaScript.

The filename determines a stable URL such as `/notes/your-slug/`. Use lowercase
letters, numbers and single hyphens. Keep the slug unique and unchanged even
when editing the title. Match the date to the filename using Europe/London
calendar dates. The release checks reject future or unpublished posts in
`_posts/`. Scheduling is disabled.

Scientific content requires Haoran Xu's review before publication. Clearly
distinguish observations, hypotheses, interpretations, and limitations. Verify
citations and publication statuses; do not publish private logs, unreviewed
manuscripts, credentials, or collaborator material without permission.

## Drafts

Only the blank template is tracked in `_drafts/`. To preview that template locally:

```bash
bundle exec jekyll serve --host 127.0.0.1 --drafts --unpublished
```

Those flags are **local preview only**. Normal builds omit drafts and posts
marked `published: false`. Files in `assets/` can still appear in the output
even if the note is hidden. Keep original material and unreviewed attachments
outside this repository. Keep `_site` out of Git.

## Figures, code, tables, and mathematics

Use the description as a short introduction. Open the body with a concrete
example or comparison and start sections at `##`. The layout supplies the
`h1` title. The archive retains tags. The article keeps its title, dates,
reading time and resource links together above the opening paragraph.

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
a standalone Markdown image or table. Begin it with `Figure 1.` or `Table 1.`
and use the appropriate number. With JavaScript enabled, the page groups the
caption and its image or table in a figure. Both remain readable without it.

```markdown
![A meaningful description](/assets/notes/your-slug/figure.png)

*Figure 1. Identify the comparison, the units and the relevant conditions.*
```

Semantic HTML is also supported (relative URL filters work here):

```html
<figure>
  <img src="{{ '/assets/notes/your-slug/figure.png' | relative_url }}"
       alt="Describe the figure and its key information">
  <figcaption>Figure 1. Explain what is measured and any relevant limitations.</figcaption>
</figure>
```

Set `math: true` for LaTeX. Kramdown accepts `$$ ... $$` inline within a
paragraph, or on separate lines for a display equation:

```text
Inline: $$p(y \mid e)$$.

$$
\hat{y} = \arg\max_y p(y \mid e)
$$
```

Math requires access to the pinned KaTeX CDN; if it is blocked, the source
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
ordering, latest-post synchronization, metadata, stable URLs, Markdown features,
RSS, citations, share links, nested assets and exclusion of unpublished material.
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
page may also be browser-cached; wait for the deployment to complete and reload.

The learning-contributions feature has been removed, including its page,
activity data, and maintenance documentation. After this change is merged
and deployed, `/learning-contributions/` and its JSON endpoint will no longer
be available; old Notion embeds will stop working. This is an intentional
removal, with no replacement route or data redirect. Earlier Git history
remains unchanged.
