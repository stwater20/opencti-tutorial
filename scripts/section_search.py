"""Build a compact chapter index with one text line per linked section."""
from html.parser import HTMLParser

SKIP = {'svg', 'script', 'style', 'button', 'noscript', 'fieldset', 'textarea'}


class SectionText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sections = []
        self.lines = []
        self.words = []
        self.heading = None
        self.ignored = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.ignored += 1
        if self.ignored:
            return
        if tag == 'section' and dict(attrs).get('id'):
            if self.sections:
                self.finish_line()
            self.sections.append({'id': dict(attrs)['id'], 'title': ''})
        if tag == 'h2' and self.sections:
            self.heading = []

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.ignored -= 1
        if tag == 'h2' and self.heading is not None:
            self.sections[-1]['title'] = ' '.join(''.join(self.heading).split())
            self.heading = None

    def handle_data(self, data):
        if not self.ignored:
            self.words.append(data)
            if self.heading is not None:
                self.heading.append(data)

    def finish_line(self):
        self.lines.append(' '.join(' '.join(self.words).split()))
        self.words.clear()


def search_entry(chapter, body):
    """Keep title/url/text usable by earlier clients, without duplicating prose."""
    parser = SectionText()
    parser.feed(body)
    parser.close()
    parser.finish_line()
    return {
        'url': 'chapters/' + chapter['slug'] + '.html',
        'title': chapter['title'],
        'text': '\n'.join(parser.lines),
        'sections': parser.sections,
    }
