/* Small, progressive enhancements; article text works without JavaScript. */
const noteContent = document.querySelector('.note-content');

// A standalone Markdown image or table can have its own italic, numbered caption.
// Leave ordinary paragraphs, inline images and hand-authored figures alone.
noteContent.querySelectorAll(':scope > p > img:only-child, :scope > table').forEach((media) => {
  const image = media.tagName === 'IMG';
  const block = image ? media.parentElement : media;
  if (image && block.textContent.trim()) return;
  const next = block.nextElementSibling;
  const label = image ? /^(?:(?:Figure|Fig\.)\s+\d+\b|[图圖]\s*\d+)/i : /^(?:Table\s+\d+\b|表\s*\d+)/i;
  const text = next?.querySelector(':scope > em:only-child');
  const captioned = next?.tagName === 'P' && text &&
    next.textContent.trim() === text.textContent.trim() && label.test(text.textContent.trim());
  if (!image && !captioned) return;
  const figure = document.createElement('figure');
  block.replaceWith(figure);
  figure.append(media);
  if (captioned) {
    const caption = document.createElement('figcaption');
    caption.append(...text.childNodes);
    figure.append(caption);
    next.remove();
  }
});

document.querySelectorAll('.note-content table').forEach((table) => {
  const scroll = document.createElement('div');
  scroll.className = 'table-scroll';
  scroll.tabIndex = 0;
  scroll.setAttribute('role', 'region');
  scroll.setAttribute('aria-label', 'Scrollable data table');
  table.before(scroll);
  scroll.append(table);
});

document.querySelectorAll('.note-content pre').forEach((block) => {
  block.tabIndex = 0;
  block.setAttribute('aria-label', 'Code block');
});

const contents = document.querySelector('.note-toc');
if (contents && noteContent) {
  const sections = noteContent.querySelectorAll('h2[id]');
  if (sections.length >= Number(contents.dataset.minSections)) {
    const list = contents.querySelector('ol');
    sections.forEach((heading) => {
      const item = document.createElement('li');
      const link = document.createElement('a');
      link.href = '#' + encodeURIComponent(heading.id);
      link.textContent = heading.textContent;
      item.append(link);
      list.append(item);
    });
    contents.hidden = false;
  }
}

const citation = document.getElementById('note-bibtex');
if (citation) {
  const actions = document.querySelector('.citation-actions');
  const bibtex = citation.textContent + '\n';
  actions.querySelector('a').href = 'data:application/x-bibtex;charset=utf-8,' + encodeURIComponent(bibtex);
  actions.querySelector('button').addEventListener('click', async () => {
    const status = actions.querySelector('[role=status]');
    try {
      await navigator.clipboard.writeText(bibtex);
      status.textContent = 'Copied.';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(citation);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      status.textContent = 'Text selected. Use ⌘C or Ctrl+C to copy.';
    }
  });
  actions.hidden = false;
}

if (noteContent && window.renderMathInElement) {
  window.renderMathInElement(noteContent, {
    delimiters: [
      { left: '$$', right: '$$', display: true },
      { left: '\\[', right: '\\]', display: true },
      { left: '\\(', right: '\\)', display: false }
    ],
    throwOnError: false,
    trust: false
  });
}
