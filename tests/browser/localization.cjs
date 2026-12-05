/* Invoked by the Django StaticLiveServerTestCase with INDIGO_TEST_URL and CHROME_BIN. */
const assert = require('node:assert/strict');
const puppeteer = require('puppeteer-core');

async function run () {
  const browser = await puppeteer.launch({
    executablePath: process.env.CHROME_BIN,
    headless: true,
    args: ['--no-sandbox']
  });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });
    await page.setCookie({ name: 'django_language', value: 'ru', url: process.env.INDIGO_TEST_URL });
    await page.setRequestInterception(true);
    page.on('request', async request => {
      // Exercise cold startup while the translation backend is slower than the HTML.
      if (request.url().includes('indigo_app-ru.json')) {
        await new Promise(resolve => setTimeout(resolve, 200));
      }
      await request.continue();
    });
    await page.evaluateOnNewDocument(() => {
      window.addEventListener('indigo.components-created', () => {
        window.firstTranslatedLabel = window.$t('Save');
      });
    });
    await page.goto(`${process.env.INDIGO_TEST_URL}/accounts/login/`, { waitUntil: 'networkidle0' });
    await page.waitForFunction(() => window.firstTranslatedLabel === 'Сохранить');
    assert.equal(await page.$eval('html', element => element.lang), 'ru');
    assert.equal(await page.evaluate(() => moment.locale()), 'ru');
    assert.match(await page.$eval('body', element => element.innerText), /Войти/);
    await page.evaluate(() => {
      const root = document.createElement('div');
      root.innerHTML = '<script id="test-taxonomy" type="application/json">[]<\/script>' +
        '<div data-vue-component="TaxonomyTOC" data-tree="#test-taxonomy"></div>' +
        '<span class="time-ago" data-timestamp="' + new Date(Date.now() - 600000).toISOString() + '"></span>';
      document.body.appendChild(root);
      window.Indigo.app.createVueComponents(root);
      const picker = document.createElement('select');
      picker.multiple = true;
      root.appendChild(picker);
      $(picker).selectpicker();
      // Re-render as HTMX does; cover the initial-load guard as well.
      root.dispatchEvent(new CustomEvent('htmx:load', { bubbles: true }));
      root.dispatchEvent(new CustomEvent('htmx:load', { bubbles: true }));
    });
    await page.waitForFunction(() => document.querySelector('la-table-of-contents-controller input'));
    assert.equal(await page.$eval('la-table-of-contents-controller input', input => input.placeholder), 'Фильтр…');
    assert.match(await page.$eval('la-table-of-contents-controller', element => element.innerText), /Развернуть всё/);
    assert.match(await page.$eval('.time-ago', element => element.innerText), /минут.*назад/);
    assert.match(await page.$eval('.bootstrap-select', element => element.innerText), /Ничего не выбрано/);
    await page.addScriptTag({ url: `${process.env.INDIGO_TEST_URL}/static/javascript/monaco/monaco.js` });
    const findLabel = await page.evaluate(() => {
      const box = document.createElement('div');
      document.body.appendChild(box);
      const editor = monaco.editor.create(box, { value: 'Текст', language: 'xml' });
      const label = editor.getSupportedActions().find(action => action.id === 'actions.find').label;
      editor.dispose();
      return label;
    });
    assert.equal(findLabel, 'Найти');
    // Narrow viewport and zoom: navigation must remain available.
    await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2 });
    await page.$eval('body', element => { element.style.zoom = '2'; });
    assert.ok(await page.$('button[type="submit"]'));
    await page.setCookie({ name: 'django_language', value: 'en', url: process.env.INDIGO_TEST_URL });
    await page.reload({ waitUntil: 'networkidle0' });
    await page.waitForFunction(() => window.firstTranslatedLabel === 'Save');
    assert.equal(await page.$eval('html', element => element.lang), 'en');
    assert.equal(await page.evaluate(() => moment.locale()), 'en');
    await page.setCookie({ name: 'django_language', value: 'fr', url: process.env.INDIGO_TEST_URL });
    await page.reload({ waitUntil: 'networkidle0' });
    await page.waitForFunction(() => window.firstTranslatedLabel === 'Sauvegarder');
    assert.equal(await page.$eval('html', element => element.lang), 'fr');
    assert.equal(await page.evaluate(() => moment.locale()), 'fr');
    assert.deepEqual(errors, []);
    console.log('Russian cold startup, Vue, HTMX timestamps, Monaco and en/ru/fr switching passed.');
  } finally {
    await browser.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
