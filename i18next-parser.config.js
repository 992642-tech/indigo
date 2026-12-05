module.exports = {
  "defaultNamespace": "indigo_app",
  "locales": [
    "en",
    "fr",
    "ru"
  ],
  "keySeparator": false,
  "createOldCatalogs": false,
  "keepRemoved": true,
  "defaultValue": (locale, namespace, key) => locale === 'en' ? key : '',
  "lexers": {
    "js": [
      {
        "lexer": "JavascriptLexer",
        "functions": ["t", "$t"]
      }
    ],
    "ts": [{ "lexer": "JavascriptLexer", "functions": ["t", "$t"] }],
    "vue": [{ "lexer": "VueLexer", "functions": ["t", "$t"] }]
  },
  "input": [
    "indigo_app/static/javascript/indigo/**/*.js",
    "indigo_app/js/**/*.{js,ts,vue}",
  ],
  "output": "indigo_app/static/i18n/$NAMESPACE-$LOCALE.json"
}
