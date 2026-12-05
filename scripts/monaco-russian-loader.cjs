/* Monaco's bundled Russian translations, distributed under the MIT license.
 * Read the matching English/Russian AMD catalogs from the locked monaco-editor
 * dependency so translations stay aligned when that dependency is rebuilt.
 */
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

module.exports = function (source) {
  const directory = path.dirname(require.resolve('monaco-editor/dev/vs/editor/editor.main.nls.js'));
  const read = filename => {
    const file = path.join(directory, filename);
    this.addDependency(file);
    let catalog;
    vm.runInNewContext(fs.readFileSync(file, 'utf8'), { define: (name, data) => { catalog = data; } });
    return catalog;
  };
  const english = read('editor.main.nls.js');
  const russian = read('editor.main.nls.ru.js');
  const messages = {};
  for (const [moduleName, values] of Object.entries(english)) {
    values.forEach((value, index) => {
      if (russian[moduleName]?.[index]) messages[value] = russian[moduleName][index];
    });
  }
  // Fail explicitly if a future Monaco release changes its NLS implementation.
  if (!source.includes('return _format(message, args);') || !source.includes('value: original,')) {
    throw new Error('Review the Russian NLS loader for the installed Monaco version.');
  }
  const helper = `\nconst russianMessages = ${JSON.stringify(messages)};\n` +
    `function russianMessage(message) {\n` +
    `  return typeof document !== 'undefined' && /^ru(?:-|$)/i.test(document.documentElement.lang)\n` +
    `    ? (russianMessages[message] || message) : message;\n}\n`;
  return helper + source
    .replace('return _format(message, args);', 'return _format(russianMessage(message), args);')
    .replace('value: original,', 'value: _format(russianMessage(message), args),');
};
