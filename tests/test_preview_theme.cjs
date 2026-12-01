const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { runInNewContext } = require('node:vm');
const source = readFileSync(`${__dirname}/../.planning/sketches/001-knowledge-workspace/theme.js`, 'utf8');

function browser(saved = null, dark = false, blocked = false) {
  const events = {};
  const control = { addEventListener: (_, handler) => { events.select = handler; } };
  const root = { dataset: {} };
  const media = {
    matches: dark,
    addEventListener: (_, handler) => { events.system = handler; },
  };
  const storage = {
    getItem: () => { if (blocked) throw Error('blocked'); return saved; },
    setItem: (key, value) => {
      if (blocked) throw Error('blocked');
      assert.equal(key, 'frontierlab-preview-theme');
      saved = value;
    },
  };
  runInNewContext(source, {
    window: { matchMedia: query => {
      assert.equal(query, '(prefers-color-scheme: dark)');
      return media;
    } },
    document: {
      documentElement: root,
      getElementById: id => { assert.equal(id, 'theme-select'); return control; },
      addEventListener: (_, handler) => { events.ready = handler; },
    },
    localStorage: storage,
  });
  const initialTheme = root.dataset.theme;
  events.ready();
  return {
    root, control, initialTheme,
    saved: () => saved,
    system: value => { media.matches = value; events.system(); },
    choose: value => { control.value = value; events.select(); },
  };
}

test('system default applies before DOM ready and follows live system changes', () => {
  const page = browser(null, true);
  assert.equal(page.initialTheme, 'dark');
  assert.equal(page.control.value, 'system');
  page.system(false);
  assert.equal(page.root.dataset.theme, 'light');
  page.system(true);
  assert.equal(page.root.dataset.theme, 'dark');
});

test('manual theme persists, overrides system, and can return to automatic', () => {
  const page = browser(null, true);
  page.choose('light');
  assert.equal(page.root.dataset.theme, 'light');
  page.system(true);
  assert.equal(page.root.dataset.theme, 'light');
  const reload = browser(page.saved(), true);
  assert.equal(reload.root.dataset.theme, 'light');
  assert.equal(reload.control.value, 'light');
  page.choose('dark');
  page.system(false);
  assert.equal(page.root.dataset.theme, 'dark');
  page.choose('system');
  assert.equal(page.root.dataset.theme, 'light');
  assert.equal(page.saved(), 'system');
});

test('invalid or blocked storage preserves automatic and manual operation', () => {
  const invalid = browser('invalid', true);
  assert.equal(invalid.control.value, 'system');
  assert.equal(invalid.root.dataset.theme, 'dark');
  const blocked = browser(null, false, true);
  blocked.choose('dark');
  assert.equal(blocked.root.dataset.theme, 'dark');
  assert.match(blocked.control.title, /存储不可用/);
});
