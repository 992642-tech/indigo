"""Validate Russian catalogs. Run after both translation extraction commands.

Requires the project's [test] dependencies and GNU gettext.
"""
import json
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import sys

import polib


ROOT = Path(__file__).resolve().parents[1]
APPS = ('indigo', 'indigo_api', 'indigo_app', 'indigo_resolver', 'indigo_social')


class Markup(HTMLParser):
    def __init__(self, value):
        super().__init__()
        self.tags = Counter()
        self.feed(value)

    def handle_starttag(self, tag, attrs):
        self.tags[(tag, tuple(sorted(attrs)))] += 1


def check():
    errors = []
    total = 0
    for app in APPS:
        path = ROOT / app / 'locale/ru/LC_MESSAGES/django.po'
        source = polib.pofile(str(ROOT / app / 'locale/en/LC_MESSAGES/django.po'))
        if not path.exists():
            errors.append(f'{app}: Russian catalog missing')
            continue
        catalog = polib.pofile(str(path))
        expected = {(e.msgctxt, e.msgid, e.msgid_plural) for e in source if not e.obsolete}
        actual = {(e.msgctxt, e.msgid, e.msgid_plural) for e in catalog if not e.obsolete}
        if expected - actual:
            errors.append(f'{app}: {len(expected - actual)} source entries missing')
        if catalog.metadata.get('Language') != 'ru':
            errors.append(f'{app}: wrong catalog language')
        for entry in catalog:
            if entry.obsolete:
                continue
            total += 1
            if not entry.translated():
                errors.append(f'{app}: untranslated or fuzzy: {entry.msgid[:100]}')
            if entry.msgid_plural and set(entry.msgstr_plural) != {0, 1, 2}:
                errors.append(f'{app}: three Russian plural forms required: {entry.msgid[:100]}')
            for value in entry.msgstr_plural.values() if entry.msgid_plural else [entry.msgstr]:
                if Markup(entry.msgid).tags != Markup(value).tags:
                    errors.append(f'{app}: markup changed: {entry.msgid[:100]}')
        result = subprocess.run(
            ['msgfmt', '--check', '--check-format', '-o', '/dev/null', str(path)],
            capture_output=True, text=True,
        )
        if result.returncode:
            errors.append(result.stderr.strip())
    directory = ROOT / 'indigo_app/static/i18n'
    source = json.loads((directory / 'indigo_app-en.json').read_text())
    russian = json.loads((directory / 'indigo_app-ru.json').read_text())
    for key in source:
        if not isinstance(russian.get(key), str) or not russian[key].strip():
            errors.append(f'JavaScript: missing translation: {key}')
        elif Counter(re.findall(r'\{\{[^}]+\}\}|\{[0-9n]+\}', key)) != Counter(
                re.findall(r'\{\{[^}]+\}\}|\{[0-9n]+\}', russian[key])):
            errors.append(f'JavaScript: placeholders changed: {key}')
    if errors:
        print('\n'.join(errors[:25]), file=sys.stderr)
        print(f'{len(errors)} translation errors', file=sys.stderr)
        return 1
    print(f'Validated {total} gettext entries and {len(source)} current JavaScript keys.')
    return 0


if __name__ == '__main__':
    sys.exit(check())
