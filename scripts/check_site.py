#!/usr/bin/env python3
"""Exercise Jekyll publishing in a temporary copy; never publish fixtures."""
import argparse
import json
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
        self.sections = []
        self.meta = {}
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            assert attrs['id'] not in self.ids, f'Duplicate ID: {attrs["id"]}'
            self.ids.add(attrs['id'])
            if tag == 'section':
                self.sections.append(attrs['id'])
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
        assert '/#projects' in doc.links, f'{file}: missing navigation link to research projects'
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


ARCHIVES = {
    '/writing/': None, '/writing/research-notes/': 'Research Note',
    '/writing/essays/': 'Essay', '/writing/short-notes/': 'Short Note',
}


def post_url(slug):
    # The article shared on X predates the Writing URL scheme.
    prefix = 'notes' if slug == 'choice-and-review' else 'writing'
    return f'/{prefix}/{slug}/'


def manifest(source):
    return json.loads(subprocess.check_output(
        ['ruby', 'scripts/check_notes.rb', '--manifest'], cwd=source, text=True))


def check_feed(destination, path, archive, expected):
    feed = ET.parse(destination / path.lstrip('/')).getroot()
    assert feed.tag == 'rss' and feed.get('version') == '2.0'
    assert feed.findtext('channel/link') == SITE + archive
    assert feed.find('channel/{http://www.w3.org/2005/Atom}link').get('href') == SITE + path
    items = feed.findall('channel/item')
    assert [i.findtext('link') for i in items] == [SITE + url for url in expected[:20]]
    for item in items:
        assert item.findtext('guid') == item.findtext('link') and item.findtext('title')
        assert parsedate_to_datetime(item.findtext('pubDate')).tzinfo
        assert item.findtext('category') in ARCHIVES.values()
        assert item.findtext('description') and '{{' not in item.findtext('description')


def check_writing(destination, posts):
    def read(url):
        return (destination / url.strip('/') / 'index.html').read_text()

    def article_links(html):
        return [url for url in Document(html).links if url not in ARCHIVES
                and re.fullmatch(r'/(?:notes|writing)/[^/]+/', url)]

    records = {post_url(post['slug']): post for post in posts}
    archive = article_links(read('/writing/'))
    assert sorted(archive) == sorted(records), 'Unexpected or missing post'
    dates = [records[url]['date'] for url in archive]
    assert dates == sorted(dates, reverse=True), 'Archive is not newest first'
    for path, form in ARCHIVES.items():
        html = read(path)
        doc = Document(html)
        assert all(key in doc.links for key in ARCHIVES)
        assert f'href="{path}" aria-current="page"' in html.split('class="writing-filters"')[1]
        expected = [url for url in archive if not form or records[url]['type'] == form]
        assert article_links(html) == expected, path
        assert ('class="empty-writing"' in html) == (not expected)
        years = sorted({records[url]['date'][:4] for url in expected}, reverse=True)
        assert re.findall(r'<h2 id="year-(\d{4})"', html) == years
        assert '/writing/feed.xml' in doc.links and 'I like figuring things out. Sometimes I write about them.' in html
    legacy = read('/notes/')
    assert 'http-equiv="refresh" content="0; url=/writing/"' in legacy
    assert 'rel="canonical" href="' + SITE + '/writing/"' in legacy
    assert '/writing/' in Document(legacy).links
    research = [url for url in archive if records[url]['type'] == 'Research Note']
    assert '/copyright/#research-disclaimer' in Document(read('/writing/research-notes/')).links
    check_feed(destination, '/notes/feed.xml', '/writing/research-notes/', research)
    check_feed(destination, '/writing/feed.xml', '/writing/', archive)
    homepage = read('/')
    home = Document(homepage)
    sections = ['research', 'projects', 'publications', 'writing', 'things-ive-built', 'about']
    assert [name for name in home.sections if name in sections] == sections
    assert {'research-notes', 'fact2act', 'things-ive-built'} <= home.ids
    assert '#things-ive-built' in home.links
    assert home.meta['og:url'] == SITE + '/' and home.meta['og:description']
    assert homepage.count('class="latest-note"') == int(bool(archive))
    if archive:
        assert homepage.index('class="latest-note"') < homepage.index('id="research"')
    else:
        assert 'No posts yet.' in homepage
    assert article_links(homepage) == archive[:1] + archive[:3]
    for url, record in records.items():
        article = read(url)
        doc = Document(article)
        assert doc.meta['og:type'] == 'article' and doc.meta['og:url'] == SITE + url
        assert doc.meta['og:image'].startswith(SITE + '/assets/') and doc.meta['og:image:alt']
        assert doc.meta['og:title'] == record['title'] and doc.meta['og:description'], url
        assert doc.meta['article:published_time'][:10] == record['date']
        assert f'<html lang="{record["lang"]}">' in article
        assert '/writing/' in doc.links and '/writing/feed.xml' in doc.links
        assert ('/assets/choice-and-review/figures.js' in doc.links) == (record['slug'] == 'choice-and-review')
        key = record['translation_key']
        for other, data in records.items():
            if key and key == data['translation_key'] and url != other:
                assert other in doc.links and f'hreflang="{data["lang"]}" href="{SITE + other}"' in article
        timing = re.search(r'<span class="note-timing">(.*?)</span>', article, re.S).group(1)
        has_estimate = re.search(r'\b[1-9]\d* min read', timing) is not None
        assert has_estimate == (url in research and record['lang'] == 'en')
        if url not in research:
            assert not {'note-bibtex', 'research-disclaimer'} & doc.ids
            assert '<details class="note-citation"' not in article
            continue
        assert 'note-bibtex' in doc.ids and 'url = {' + SITE + url + '}' in unescape(article)
        assert 'research-disclaimer' in doc.ids and 'All rights reserved unless otherwise stated.' in article
        assert article.index('id="note-bibtex"') < article.index('id="research-disclaimer"')
        assert f'© {record["date"][:4]} Haoran Xu' in article
        if record['slug'] == 'choice-and-review':
            cards = re.findall(r'<figure class="cr-figure cr-score".*?</figure>', article, re.S)
            assert len(cards) == 2 and cards[0] == cards[1]
            assert re.findall(r'data-review="([^"]+)"', article) == ['order', 'supplier']
            assert 'cr-bid' in doc.ids and 'Mathematical Note' in article and 'katex@' in article
            assert '/assets/choice-and-review/figures.css' in doc.links
            assert article.index('Mathematical Note') < article.index('id="cr-bid"')
            assert 'xu2026-choice-and-review' in article and 'class="note-deck"' not in article


def check_static(destination):
    rights = (destination / 'copyright/index.html').read_text()
    assert {'citation', 'reuse', 'software-data', 'other-material', 'permissions',
            'research-disclaimer'} <= Document(rights).ids
    assert 'mailto:hr.xu.albert@gmail.com' in Document(rights).links
    assert 'not been peer reviewed' in rights and 'my collaborators' in rights
    for name in ['assets/profile.jpg']:
        assert (ROOT / name).read_bytes() == (destination / name).read_bytes(), name
    for excluded in ['_drafts', 'README.md', 'LOCAL_NOTES.md', 'publish.sh', 'scripts',
                     'Gemfile', 'Gemfile.lock', 'learning-contributions', '.local-tools', 'Drafts', 'Ready', 'Ideas',
                     'Attachments', 'Figures', 'Templates', 'Published', '.obsidian']:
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
    posts = manifest(ROOT)
    build(ROOT, ROOT / '_site')
    check_routes(ROOT / '_site')
    check_static(ROOT / '_site')
    check_writing(ROOT / '_site', posts)
    if args.production_only:
        return

    with tempfile.TemporaryDirectory(prefix='homepage-check-') as folder:
        temp = Path(folder).resolve()
        source = temp / 'source'
        shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns(
            '.git', '_site', 'vendor', '.bundle', '.jekyll-cache', '.local-tools', '._*', '.DS_Store',
            '_posts', '_drafts', 'LOCAL_NOTES.md', 'publish.sh', '.obsidian', 'Drafts', 'Ready',
            'Ideas', 'Attachments', 'Figures', 'Templates', 'Published'))
        (source / '_posts').mkdir()
        (source / '_drafts').mkdir()
        if (source / 'assets/notes').exists():
            shutil.rmtree(source / 'assets/notes')
        # Check that bare archives still work and never serve loose vault attachments.
        (source / 'Attachments').mkdir()
        (source / 'Attachments/private.txt').write_text('PRIVATE_SENTINEL')
        empty = temp / 'empty'
        build(source, empty)
        check_static(empty)
        check_routes(empty)
        check_writing(empty, [])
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
        def fixture(number, date, title, form, body, options=''):
            (source / '_posts' / f'{date}-rendering-check-{number}.md').write_text(
                f'---\nlayout: note\ntitle: "{title}"\ndate: {date}\ntype: "{form}"\n'
                + options + '---\n' + body + '\n')

        fixture(1, '2023-03-01', 'English rendering check', 'Essay',
                'English text for testing alternate language links.',
                'lang: en\ntranslation_key: language-check\n')
        fixture(2, '2024-01-02', 'Reading time', 'Research Note', 'word ' * 221,
                'toc: false\n')
        fixture(3, '2024-01-03', '中文排版测试', 'Essay',
                '脚注测试段落。[^1]\n\n'
                '## 二级标题\n\n中文标点测试。'
                '这里包含 “English” 和中文。\n\n'
                '![只用于排版测试的图形](/assets/notes/rendering-check-3/example.svg)\n\n'
                '*图 1. 图注与正文对齐。*\n\n[^1]: 用来测试脚注和返回链接。',
                'lang: zh-Hans\ntranslation_key: language-check\n')
        fixture(4, '2024-01-04', 'Rendering check 4 — layout & typography (100%)', 'Research Note',
                rich_body, 'math: true\nupdated: 2024-02-02\npaper_url: "https://arxiv.org/abs/2606.07316"\n'
                'code_url: "https://github.com/HrxuAlbert/FBA_ENCODER"\ndata_url: "https://example.org/data"\n'
                'description: "Temporary fixture for checking the publishing system."\n'
                'tags: [test-only, rendering]\n'
                'image: /assets/notes/rendering-check-4/check.svg\nimage_alt: "Test & preview"\n')
        fixture(5, '2025-05-12', '短记标题测试', 'Short Note', '一句话，测试排版。', 'lang: zh\n')
        for number, name in [(3, 'example'), (4, 'check')]:
            folder = source / f'assets/notes/rendering-check-{number}'
            folder.mkdir(parents=True)
            (folder / f'{name}.svg').write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 180">'
                '<rect width="720" height="180" fill="#f5f5f5"/>'
                '<text x="40" y="100" font-size="24" fill="#333333">Local rendering check</text></svg>')
        records = manifest(source)
        # Invalid public sources should fail even when Jekyll would ignore them.
        for field in ['type: Memo', 'lang: unknown', 'lang: en\ntranslation_key: language-check',
                      'published: false', 'private: secret']:
            rejected = source / '_posts/2024-01-07-rejected.md'
            rejected.write_text(f'---\ntitle: Test\n{field}\n---\nUnreleased text.')
            result = subprocess.run(['ruby', 'scripts/check_notes.rb'], cwd=source, capture_output=True)
            assert result.returncode and b'rejected.md' in result.stderr, field
            rejected.unlink()
        (source / '_posts/2024-02-01-unpublished-check.md').write_text(
            '---\ntitle: Hidden fixture\npublished: false\n---\nUNPUBLISHED_SENTINEL')
        (source / '_drafts/hidden-check.md').write_text('---\ntitle: Draft fixture\n---\nDRAFT_SENTINEL')
        (source / '_posts/2999-01-01-future-check.md').write_text('---\ntitle: Future fixture\n---\nFUTURE_SENTINEL')
        destination = args.fixture_output.resolve() if args.fixture_output else temp / 'built'
        build(source, destination)
        check_routes(destination)
        check_static(destination)
        check_writing(destination, records)
        homepage = (destination / 'index.html').read_text()
        index = (destination / 'writing/index.html').read_text()
        expected = [post_url(f'rendering-check-{n}') for n in [5, 4, 3, 2, 1]]
        assert [link for link in Document(index).links if link in expected] == expected
        assert '短记标题测试' in homepage.split('id="research"')[0]
        assert 'Rendering check 4 — layout &amp; typography (100%)' in homepage
        note = (destination / 'writing/rendering-check-4/index.html').read_text()
        assert 'test-only' not in index and 'test-only' not in note
        essay = (destination / 'writing/rendering-check-3/index.html').read_text()
        assert 'class="footnotes"' in essay and 'example.svg' in essay and 'lang="zh-Hans"' in essay
        assert 'note-deck' not in essay and 'note-toc' not in essay and 'katex@' not in essay
        assert '脚注测试段落' in Document(essay).meta['og:description']
        tiny = (destination / 'writing/rendering-check-5/index.html').read_text()
        assert '一句话，测试排版。' in tiny and 'lang="zh"' in tiny
        assert not any(k in tiny for k in ['note-toc', 'note-deck', 'katex@', 'note-resources', 'hreflang'])
        assert note.index('<p>This opening') < note.index('<h2 id="rendering-check"')
        for marker in ['Research Note', '2024-01-04', 'note-deck', 'entry-meta', '<table>', '<blockquote>',
                       '<p><em>Table 1.', '<p><em>Figure 1.', 'alt="Test rectangle in Markdown"',
                       '<ol>', '<ul>', '<figcaption>', 'language-python', 'katex@0.19.1',
                       '/assets/notes.css', '/assets/notes.js', '/assets/notes/rendering-check-4/check.svg',
                       'Last updated', 'article:modified_time', 'Related paper', 'note-resources',
                       'note-toc', 'note-bibtex', '1 min read', 'Copy BibTeX']:
            assert marker in note, f'Missing article feature: {marker}'
        assert r'layout \& typography (100\%)' in unescape(note)
        assert Document(note).meta['og:image:alt'] == 'Test & preview'
        short = (destination / 'writing/rendering-check-2/index.html').read_text()
        assert '2 min read' in short
        assert not any(s in short for s in ['note-resources', 'note-toc', 'Last updated', 'katex@'])
        for file in [*destination.rglob('*.html'), *destination.rglob('*.xml')]:
            text = file.read_text()
            assert not any(marker in text for marker in ['UNPUBLISHED_SENTINEL', 'DRAFT_SENTINEL', 'FUTURE_SENTINEL'])
        assert not list((destination / 'writing').glob('*-template'))
        print('PASS — Writing archives, years, latest links, three forms, language pairs, '
              'RSS feeds, legacy routes, math, figures, citations, metadata and draft isolation.')


if __name__ == '__main__':
    main()
