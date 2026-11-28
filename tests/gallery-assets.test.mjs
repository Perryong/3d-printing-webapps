import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';

test('gallery ships fourteen printable designs with local previews and colour downloads', () => {
  const manifest = resolve('public/singapore-products/catalog.json');
  assert.ok(existsSync(manifest), 'Gallery catalog is not generated yet');
  const products = JSON.parse(readFileSync(manifest, 'utf8'));
  assert.equal(products.length, 14);
  assert.equal(new Set(products.map(p => p.id)).size, 14);
  assert.deepEqual(products.map(p => p.id), ['wafer-coin-collector', 'kopitiam-keycap-clicker', 'tutu-keychain', 'chope-marker', 'peranakan-coaster', 'iced-gem-biscuit-clicker', 'pineapple-tart-clicker', 'ang-ku-kueh-clicker', 'mini-dumpling-clicker', 'kopi-drink-keychain', 'teh-drink-keychain', 'bandung-drink-keychain', 'cola-can-keychain', 'root-beer-can-keychain']);
  assert.ok(products.some(p => p.id === 'tutu-keychain'));
  assert.ok(!products.some(p => /hdb-pencil-pot|dragon-playground-watch-holder|dragon-cable-rest|kopi-clip-cup|lapis-stack|lapis-bloom|tutu-touch/.test(p.id)));
  for (const clicker of products.filter(p => p.stl && p.id.endsWith('clicker'))) assert.ok(clicker.threemf?.endsWith('.3mf'));
  const dumpling = products.find(p => p.id === 'mini-dumpling-clicker');
  assert.equal(dumpling.status, 'Printable prototype');
  assert.ok(dumpling.threemf?.endsWith('.3mf'));
  assert.ok(dumpling.stlParts?.endsWith('.zip'));
  assert.equal(dumpling.sourceUrl, undefined);
  for (const removed of ['hdb-pencil-pot', 'dragon-playground-watch-holder', 'hawker-bakes-clicker', 'kaya-toast-egg-clicker', 'curry-puff-clicker']) {
    assert.ok(!existsSync(resolve('public/singapore-products', removed)));
  }
  const drinks = products.filter(p => /-drink-keychain$|-can-keychain$/.test(p.id));
  assert.equal(drinks.length, 5);
  assert.ok(!products.some(p => /boba|bubble/i.test(p.title)));
  for (const drink of drinks) assert.ok(drink.threemf?.endsWith('.3mf'));
  const prints = products.filter(p => p.stl);
  assert.equal(prints.length, 14);
  for (const product of prints) {
    for (const asset of [product.viewer, product.preview, product.blend, product.stl, product.stlParts, product.threemf].filter(Boolean)) {
      assert.ok(asset.startsWith('/singapore-products/'), asset);
      assert.ok(existsSync(resolve('public', '.' + asset)), asset);
    }
    const html = readFileSync(resolve('public', '.' + product.viewer), 'utf8');
    assert.ok(html.includes('getContext(\'webgl\''), 'Actual mesh renderer required');
    assert.ok(!html.includes('@@GEOMETRY@@'));
    if (product.stl) {
      const stl = readFileSync(resolve('public', '.' + product.stl));
      assert.equal(stl.length, 84 + 50 * stl.readUInt32LE(80));
      assert.ok(stl.readUInt32LE(80) > 0);
      assert.equal(product.status, 'Printable prototype');
    } else assert.equal(product.status, 'Concept only');
  }
});

test('production supports opening the gallery URL directly', () => {
  const config = JSON.parse(readFileSync(resolve('vercel.json'), 'utf8'));
  assert.ok(config.rewrites.some(rule => rule.source === '/singapore-gallery' && rule.destination === '/index.html'));
});
