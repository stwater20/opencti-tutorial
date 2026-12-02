"""Expand explicit, local HTML fragments before evidence and page rendering."""
import re

def expand_fragments(body, directory):
    def include(match):
        path=directory/match.group(1)
        text=path.read_text()
        if '{{include:' in text:
            raise ValueError(f'Nested fragment includes are not supported: {path}')
        return text
    return re.sub(r'\{\{include:([a-z0-9-]+\.html)\}\}',include,body)
