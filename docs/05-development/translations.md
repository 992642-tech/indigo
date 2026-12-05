# Translation maintenance

## Language settings and catalogs

Enabled UI languages live in `indigo/settings.py::LANGUAGES`; extraction languages live in `i18next-parser.config.js::locales`. Keep these aligned with static catalogs in `indigo_app/static/i18n/`. Django catalogs live under each active app's `locale/<language>/LC_MESSAGES/django.po`. Crowdin mappings live in `crowdin.yml`.

Russian UI uses `ru`; a Russian document uses `rus` in FRBR identifiers. Document exports follow document language, independently of the UI. Do not translate API keys, XML markup, stored activity verbs, permission group names or badge slugs.

## Update and verify translations

Install the project's `[test]` Python dependencies, npm lockfile dependencies, GNU gettext and the Sass CLI. Integration tests need PostgreSQL; PDF checks need Apache FOP and a Java runtime. Chrome is optional for the browser test. Use the existing development setup in `docs/running/index.rst`.

From the repository root in the project environment:

```bash
scripts/extract-translations.sh
npm run extract-translations
# Translate newly extracted entries in the existing PO/JSON catalogs.
python scripts/check-russian-translations.py
python manage.py compilemessages -l ru
npm run lint
flake8 indigo_app/context_processors.py indigo_app/views/tasks.py indigo_social/default_badges.py indigo_app/tests/test_localization.py indigo_app/tests/test_localization_browser.py scripts/check-russian-translations.py
npx webpack
python manage.py test indigo_app.tests.test_localization indigo_app.tests.test_users indigo_social.tests
```

`check-russian-translations.py` requires every current English source entry/key to have a Russian translation, rejects fuzzy/empty entries, checks three gettext plural forms, preserves HTML tags/attributes and JavaScript placeholders, and runs `msgfmt --check --check-format`. It validates the existing catalogs; it does not prove that unwrapped source strings have been extracted. Review new UI strings during code review.

The JavaScript extractor retains historical keys and does not create `_old.json` files. Use natural-language keys without namespace separators (`:`), or specify namespaces deliberately. Russian gettext uses three integer plural forms; i18next supports its own locale-aware plural rules. New counted messages must use the corresponding plural API rather than concatenated English suffixes.

## Browser and export checks

```bash
CHROME_BIN='/path/to/chrome' python manage.py test indigo_app.tests.test_localization_browser
python manage.py test indigo_api.tests.test_pdf
```

The browser check uses an isolated static directory. It verifies a delayed Russian catalog on cold startup, Vue labels, HTMX timestamps, Bootstrap-select, Monaco's Find action and switching to English and French with an English browser language. The PDF round-trip in `test_localization.py` verifies Cyrillic text extraction, including `ё`; it is skipped when FOP is absent. `pypdf` is a test-only dependency. The existing PDF suite also checks generated layout. A viewport smoke check does not replace editorial review of all screens.

`scripts/monaco-russian-loader.cjs` reads matching English/Russian NLS catalogs from the installed `monaco-editor` version. It fails the build if Monaco's NLS implementation changes incompatibly; review the loader when upgrading Monaco. Do not edit the dependency's translations manually.

Monaco's worker hash is computed before the custom loader. The localized worker therefore uses a separate `.worker.i18n` filename tag in `webpack.config.js`; change that tag too if the loader is modified without a Monaco upgrade, to invalidate immutable worker caches.

## Build and release

Run the full Django test suite after integration. Build `npx webpack`, compile Russian `.mo` files, then build Sass and collect static files as part of the same release artifact. Commit generated assets and `.mo` files according to the existing README workflow.

```bash
python manage.py compilescss
python manage.py collectstatic --noinput -i docs -i '*.scss'
python manage.py test
```

Use a fresh build directory for static collection so old hashed assets are not mixed with debug source glob patterns. Verify that `indigo_app-ru.json` is present in the generated manifest before release. Deploy application code, compiled catalogs and static files together. Keep the existing default UI language unless a deployment explicitly changes it. Roll back to the prior complete artifact if necessary; existing `ru` preferences must still have a supported fallback.
