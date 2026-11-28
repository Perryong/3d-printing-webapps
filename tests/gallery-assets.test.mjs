import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';

test('gallery ships eleven printable designs and a credited external design', () => {
  const manifest = resolve('public/singapore-products/catalog.json');
  assert.ok(existsSync(manifest), 'Gallery catalog is not generated yet');
  const products = JSON.parse(readFileSync(manifest, 'utf8'));
  assert.equal(products.length, 12);
  assert.equal(new Set(products.map(p => p.id)).size, 12);
  assert.deepEqual(products.map(p => p.id), ['wafer-coin-collector', 'kopitiam-keycap-clicker', 'tutu-keychain', 'chope-marker', 'peranakan-coaster', 'hawker-bakes-clicker', 'kaya-toast-egg-clicker', 'iced-gem-biscuit-clicker', 'curry-puff-clicker', 'pineapple-tart-clicker', 'ang-ku-kueh-clicker', 'mini-dumpling-clicker']);
  assert.ok(products.some(p => p.id === 'tutu-keychain'));
  assert.ok(!products.some(p => /hdb-pencil-pot|dragon-playground-watch-holder|dragon-cable-rest|kopi-clip-cup|lapis-stack|lapis-bloom|tutu-touch/.test(p.id)));
  for (const clicker of products.filter(p => p.stl && p.id.endsWith('clicker'))) assert.ok(clicker.threemf?.endsWith('.3mf'));
  const external = products.find(p => p.id === 'mini-dumpling-clicker');
  assert.equal(external.status, 'Creator design');
  assert.equal(external.creator, 'CritterCRAFT');
  assert.equal(external.sourceUrl, 'https://makerworld.com/en/models/2856174-mini-dumpling-clicker-fidget-toy');
  for (const field of ['stl', 'threemf', 'viewer', 'preview', 'blend']) assert.equal(external[field], undefined);
  for (const removed of ['hdb-pencil-pot', 'dragon-playground-watch-holder']) {
    assert.ok(!existsSync(resolve('public/singapore-products', removed)));
  }
  const prints = products.filter(p => p.stl);
  assert.equal(prints.length, 11);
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
