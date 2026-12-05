# Russian localization

## Objective and scope

Provide Russian UI, validation, editor actions, profiles, tasks, notifications and generated document labels using the existing Django gettext and i18next infrastructure. Base revision: `d861d4d879e7a6bca5f59b00c20a3c7d565fc04a`. Implementation branch: `codex/russian-localization`.

UI locale `ru` and document language `rus` are independent. Changing UI language must not rewrite documents, FRBR identifiers, XML tags or API values. Retain the existing default language and selectable English/French. Russian jurisdiction rules and translating legislation are outside this change.

## Implemented behavior

Russian is selectable in the existing profile forms. Django and i18next share the request language; English remains the default/fallback. The application waits for i18next before creating components. Vue components, Bootstrap-select defaults, Moment, Luxon and the HTML language attribute follow that locale.

The five active Django catalogs contain 1,482 translated entries. The current JavaScript source catalog contains 66 translated keys; the Russian JSON also retains older keys for compatibility. Source extraction covers legacy JavaScript, JS/TS/Vue components and `.email` templates. `indigo_za` has no current translatable source strings; its obsolete Crowdin source was removed. Resolver translations are included in Crowdin.

Task bulk operations use gettext plural forms rather than English suffixes. Activity verbs and badge labels are translated for display; stored activity values, badge slugs and permission group names retain their original identifiers. Monaco's Russian strings come from its locked MIT-licensed dependency through `scripts/monaco-russian-loader.cjs`; original English labels remain available to Monaco and non-Russian sessions.

Terminology: Work → «правовой акт», Expression → «редакция», Task → «задача», Commencement → «вступление в силу». Document structure terms remain dependent on the original legal tradition; source legislation and markup examples are not automatically translated.

## Acceptance and verification

All active extracted entries must be translated with matching placeholders and valid plural forms, no fuzzy translations, and no broken markup. Profile language must persist across reloads. Server, client, dates and accessible document language must agree even with a differently configured browser. Exports follow document language, not UI language. Check 0, 1, 2, 5, 11, 21, 22, 25 and applicable decimals.

Operational commands and dependencies: [Translation maintenance](../05-development/translations.md).

## Verification

Verified locally on 2026-12-06:

- All 1,482 current gettext entries and 66 current JavaScript keys pass completeness, markup, placeholder and gettext-format checks. Re-extraction preserves messages, translations, plural forms and flags.
- Webpack builds successfully, with existing Monaco asset-size warnings. Production static collection includes the hashed Russian JSON catalog and a syntactically valid combined JavaScript bundle.
- The full Django run executed 726 tests. Four errors in three tests were caused by missing Poppler utilities; those three tests passed after installing isolated Poppler. The browser test was skipped in that run and verified separately with Chrome.
- A subsequent 38-test work/form run covers the final translated document-type choices without changing their API codes. Cyrillic PDF text extraction and document/UI language separation pass.
- Project-wide flake8 reports 420 existing findings. No findings occur on changed lines; the changed/new Python components otherwise pass targeted flake8. Existing work-form findings match the baseline exactly.

Dependencies live in `.venv` and `node_modules`; neither is versioned. Test-only Java/FOP/Poppler tools were isolated outside the worktree. No remote writes or deployment have been performed.
