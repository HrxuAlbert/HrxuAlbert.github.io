#!/usr/bin/env python3
"""Exercise Jekyll publishing in a temporary copy; never publish fixtures."""
import argparse
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE = 'https://hrxualbert.github.io'


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids, self.links, self.images = set(), [], []
        self.meta = {}
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            assert attrs['id'] not in self.ids, f'Duplicate ID: {attrs["id"]}'
            self.ids.add(attrs['id'])
        if tag == 'a' and 'href' in attrs:
            self.links.append(attrs['href'])
        if tag == 'meta' and 'property' in attrs:
            self.meta[attrs['property']] = attrs['content']
        if tag == 'link' and attrs.get('rel') in ('alternate', 'stylesheet', 'canonical'):
            self.links.append(attrs['href'])
        if tag == 'script' and 'src' in attrs:
            self.links.append(attrs['src'])
        if tag == 'img':
            assert attrs.get('alt'), 'Image is missing meaningful alt text'
            self.images.append(attrs['src'])


def build(source, destination):
    # Jekyll 3 expects consistent real paths (macOS aliases /var to /private/var).
    source, destination = source.resolve(), destination.resolve()
    subprocess.run(['bundle', 'exec', 'jekyll', 'build', '--strict_front_matter',
                    '--source', str(source), '--destination', str(destination)],
                   cwd=source, check=True)


def check_routes(destination):
    used = set()
    for file in destination.rglob('*.html'):
        doc = Document(file.read_text())
        assert '/copyright/' in doc.links, f'{file}: missing footer link to Copyright & Reuse'
        if 'og:image' in doc.meta:
            doc.images.append(doc.meta['og:image'])
        for reference in doc.links + doc.images:
            url = urlsplit(reference)
            assert url.scheme in ('', 'https', 'http', 'mailto', 'tel'), f'{file}: unsupported link protocol'
            if (url.scheme or url.netloc) and url.netloc != urlsplit(SITE).netloc:
                continue
            target = (destination / unquote(url.path.lstrip('/')) if url.path.startswith('/')
                      else file.parent / unquote(url.path)) if url.path else file
            if target.is_dir():
                target /= 'index.html'
            assert destination in target.resolve().parents, f'{file}: URL outside site'
            assert target.is_file(), f'{file}: broken local URL {reference}'
            if target.parent.parent == destination / 'assets/notes' and file.parent.name == target.parent.name:
                used.add(target)
            if url.fragment and target.suffix == '.html':
                assert unquote(url.fragment) in Document(target.read_text()).ids, reference
    for asset in (destination / 'assets/notes').rglob('*'):
        assert not asset.is_file() or asset in used, f'Unreferenced note asset: {asset.name}'


def check_notes(destination, slugs):
    feed = ET.parse(destination / 'notes/feed.xml').getroot()
    assert feed.tag == 'rss' and feed.get('version') == '2.0'
    assert feed.findtext('channel/link') == SITE + '/notes/'
    items = feed.findall('channel/item')
    def links(filename):
        return [url for url in Document((destination / filename).read_text()).links
                if re.fullmatch(r'/notes/[^/]+/', url)]
    archive = links('notes/index.html')
    assert '/copyright/#research-disclaimer' in Document((destination / 'notes/index.html').read_text()).links
    assert sorted(archive) == sorted(f'/notes/{slug}/' for slug in slugs), 'Unexpected or missing note'
    homepage = (destination / 'index.html').read_text()
    assert homepage.count('class="latest-note"') == int(bool(archive)), 'Unexpected or missing latest link'
    if archive:
        assert homepage.index('class="latest-note"') < homepage.index('id="research"')
    assert links('index.html') == archive[:1] + archive[:3], 'Latest link or homepage list disagrees with archive'
    assert [row.findtext('link') for row in items] == [SITE + url for url in archive[:20]]
    for item in items:
        assert item.findtext('guid') == item.findtext('link') and item.findtext('title')
        assert parsedate_to_datetime(item.findtext('pubDate')).tzinfo
    for url in archive:
        article = (destination / url.strip('/') / 'index.html').read_text()
        doc = Document(article)
        assert doc.meta['og:type'] == 'article' and doc.meta['og:url'] == SITE + url
        assert doc.meta['og:image'].startswith(SITE + '/assets/') and doc.meta['og:image:alt']
        assert doc.meta['og:title'] and doc.meta['og:description'] and doc.meta['article:published_time']
        assert 'note-bibtex' in doc.ids and 'url = {' + SITE + url + '}' in unescape(article)
        assert re.search(r'\b[1-9]\d* min read', article)
        assert 'research-disclaimer' in doc.ids and 'All rights reserved unless otherwise stated.' in article
        assert article.index('id="note-bibtex"') < article.index('id="research-disclaimer"')
        year = doc.meta['article:published_time'][:4]
        assert f'© {year} Haoran Xu' in article, 'Use the original publication year for the note'


def check_static(destination):
    rights = (destination / 'copyright/index.html').read_text()
    assert {'citation', 'reuse', 'software-data', 'other-material', 'permissions',
            'research-disclaimer'} <= Document(rights).ids
    assert 'mailto:hr.xu.albert@gmail.com' in Document(rights).links
    assert 'not been peer reviewed' in rights and 'my collaborators' in rights
    for name in ['assets/profile.jpg']:
        assert (ROOT / name).read_bytes() == (destination / name).read_bytes(), name
    for excluded in ['_drafts', 'README.md', 'LOCAL_NOTES.md', 'publish.sh', 'scripts',
                     'Gemfile', 'Gemfile.lock', 'learning-contributions']:
        assert not (destination / excluded).exists(), f'Source leaked: {excluded}'
    assert not (ROOT / 'learning-contributions').exists(), 'Retired source directory remains'


def main():
    if not __debug__:
        raise SystemExit('Enable Python assertions to run the site checks.')
    local_gems = ROOT / 'vendor/local-gems'
    if (local_gems / 'bin/bundle').is_file():
        os.environ.update(GEM_HOME=str(local_gems), GEM_PATH=str(local_gems),
                          PATH=str(local_gems / 'bin') + os.pathsep + os.environ['PATH'])
    parser = argparse.ArgumentParser()
    parser.add_argument('--fixture-output', type=Path,
                        help='Keep a built, test-only site outside the repository for browser QA')
    parser.add_argument('--production-only', action='store_true', help='Skip the synthetic rendering tests')
    args = parser.parse_args()
    if args.fixture_output:
        target = args.fixture_output.resolve()
        assert ROOT != target and ROOT not in target.parents, 'Keep fixture output outside the repository'
        assert not target.exists() or not any(target.iterdir()), 'Choose an empty directory for fixtures'
    subprocess.run(['ruby', 'scripts/check_notes.rb'], cwd=ROOT, check=True)
    slugs = [re.sub(r'^\d{4}-\d{2}-\d{2}-', '', p.stem) for p in (ROOT / '_posts').glob('*.md')]
    assert len(slugs) == len(set(slugs)), 'Duplicate post slug would overwrite an article URL'
    build(ROOT, ROOT / '_site')
    check_routes(ROOT / '_site')
    check_static(ROOT / '_site')
    check_notes(ROOT / '_site', slugs)
    if not slugs:
        for name in ['index.html', 'notes/index.html']:
            assert 'No notes published yet.' in (ROOT / '_site' / name).read_text()
    if args.production_only:
        return

    with tempfile.TemporaryDirectory(prefix='homepage-check-') as folder:
        temp = Path(folder).resolve()
        source = temp / 'source'
        shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns(
            '.git', '_site', 'vendor', '.bundle', '.jekyll-cache', '.local-tools', '._*', '.DS_Store',
            '_posts', '_drafts', 'LOCAL_NOTES.md', 'publish.sh'))
        (source / '_posts').mkdir()
        (source / '_drafts').mkdir()
        if (source / 'assets/notes').exists():
            shutil.rmtree(source / 'assets/notes')
        rich_body = r'''
This opening checks the reading column before the first heading. It uses
temporary text, so it never appears in the public archive or feed.

## Rendering check

This temporary fixture tests web typography and navigation.

An inline equation: $$p(y \mid e)$$.

$$
\hat{y} = \arg\max_y p(y \mid e)
$$

> An observation is different from an interpretation.

## Lists and code

1. First check
2. Second check

- A list item
- Another item

Inline `code`, a [paper link](https://arxiv.org/abs/2606.07316), and a
[repository link](https://github.com/HrxuAlbert/FBA_ENCODER).

```python
def rendering_check(evidence):
    return {"long_line": "this_is_a_deliberately_long_unbroken_test_string_to_verify_horizontal_scrolling_inside_code_blocks_on_a_small_mobile_screen"}
```

## Tables and figures

| Header one | Header two | Header three | Header four | Header five | Header six |
| --- | --- | --- | --- | --- | --- |
| Example | Example | Example | Example | Example | Example |

*Table 1. A long table should scroll without moving the rest of the page.*

![Test rectangle in Markdown](/assets/notes/rendering-check-4/check.svg)

*Figure 1. A caption with a [link](https://example.org/) below the Markdown image.*

<figure>
<img src="{{ '/assets/notes/rendering-check-4/check.svg' | relative_url }}" alt="A labelled rendering test rectangle">
<figcaption>Figure 2. A local rendering fixture, with no research data.</figcaption>
</figure>
'''
        for number in range(1, 5):
            body = rich_body if number == 4 else 'A local software test fixture.\n'
            options = ''
            if number == 4:
                options = ('math: true\nupdated: 2024-02-02\npaper_url: "https://arxiv.org/abs/2606.07316"\n'
                           'code_url: "https://github.com/HrxuAlbert/FBA_ENCODER"\ndata_url: "https://example.org/data"\n'
                           'image: /assets/notes/rendering-check-4/check.svg\nimage_alt: "Test & preview"\n')
            if number == 2:
                options = 'toc: false\n'
                body = 'word ' * 221
            (source / '_posts' / f'2024-01-0{number}-rendering-check-{number}.md').write_text(
                f'---\nlayout: note\ntitle: "Rendering check {number} — layout & typography (100%)"\n'
                f'date: 2024-01-0{number}\ntype: "Experiment Note"\n'
                'description: "Temporary fixture for checking the publishing system."\n'
                'tags: [test-only, rendering]\n' + options + '---\n' + body)
        (source / '_posts/2024-02-01-unpublished-check.md').write_text(
            '---\ntitle: Hidden fixture\npublished: false\n---\nUNPUBLISHED_SENTINEL')
        (source / '_drafts/hidden-check.md').write_text('---\ntitle: Draft fixture\n---\nDRAFT_SENTINEL')
        (source / '_posts/2999-01-01-future-check.md').write_text('---\ntitle: Future fixture\n---\nFUTURE_SENTINEL')
        (source / 'assets/notes/rendering-check-4').mkdir(parents=True)
        (source / 'assets/notes/rendering-check-4/check.svg').write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 180">'
            '<rect width="720" height="180" fill="#f5f5f5"/>'
            '<text x="40" y="100" font-size="24" fill="#333333">Local rendering check</text></svg>')
        destination = args.fixture_output.resolve() if args.fixture_output else temp / 'built'
        build(source, destination)
        check_routes(destination)
        check_static(destination)
        check_notes(destination, [f'rendering-check-{n}' for n in range(1, 5)])
        homepage = (destination / 'index.html').read_text()
        index = (destination / 'notes/index.html').read_text()
        expected = [f'/notes/rendering-check-{n}/' for n in [4, 3, 2, 1]]
        assert [link for link in Document(index).links if link in expected] == expected
        assert [link for link in Document(homepage).links if link in expected] == [expected[0], *expected[:3]]
        assert 'Rendering check 4 — layout &amp; typography (100%)' in homepage.split('id="research"')[0]
        note = (destination / 'notes/rendering-check-4/index.html').read_text()
        assert 'test-only' in index and 'class="tag-list"' in index
        assert 'class="tag-list"' not in note and 'test-only' not in note
        assert note.index('<p>This opening') < note.index('<h2 id="rendering-check"')
        for marker in ['Experiment Note', '2024-01-04', 'note-deck', 'entry-meta', '<table>', '<blockquote>',
                       '<p><em>Table 1.', '<p><em>Figure 1.', 'alt="Test rectangle in Markdown"',
                       '<ol>', '<ul>', '<figcaption>', 'language-python', 'katex@0.19.1',
                       '/assets/notes.css', '/assets/notes.js', '/assets/notes/rendering-check-4/check.svg',
                       'Last updated', 'article:modified_time', 'Related paper', 'note-resources',
                       'note-toc', 'note-bibtex', '1 min read', 'Copy BibTeX']:
            assert marker in note, f'Missing article feature: {marker}'
        assert r'layout \& typography (100\%)' in unescape(note)
        assert Document(note).meta['og:image:alt'] == 'Test & preview'
        short = (destination / 'notes/rendering-check-2/index.html').read_text()
        assert '2 min read' in short
        assert not any(s in short for s in ['note-resources', 'note-toc', 'Last updated', 'katex@'])
        for file in [*destination.rglob('*.html'), destination / 'notes/feed.xml']:
            text = file.read_text()
            assert not any(marker in text for marker in ['UNPUBLISHED_SENTINEL', 'DRAFT_SENTINEL', 'FUTURE_SENTINEL'])
        assert not (destination / 'notes/research-note-template').exists()
        print('PASS: production build; local links; preserved photo; retired heatmap absent; empty state; '
              'post ordering; latest-three preview; metadata; permanent URLs; Markdown; '
              'assets; RSS; sharing; reading time; citations; copyright; disclaimer; optional metadata; '
              'drafts, unpublished posts, and future posts excluded.')


if __name__ == '__main__':
    main()
