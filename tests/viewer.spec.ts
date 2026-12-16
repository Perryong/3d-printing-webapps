import { test, expect } from '@playwright/test';
import { BoxGeometry, Mesh } from 'three';
import { STLExporter } from 'three/addons/exporters/STLExporter.js';

test('inspection modes, dimensions, files, fullscreen and invalid STL', async ({page}) => {
  await page.goto('/');
  const load = async (name: string, size: number) => page.locator('input[type=file]').first().setInputFiles({name, mimeType:'application/octet-stream', buffer:Buffer.from(new STLExporter().parse(new Mesh(new BoxGeometry(size,30,40))))});
  await load('ascii.stl',20);
  await expect(page.locator('.viewer-dimension').first()).toBeVisible();
  for (const name of ['Grey solid', 'Wireframe', 'X-ray', 'Solid + edges']) {
    await page.getByRole('button',{name,exact:true}).click();
    await expect(page.getByRole('button',{name,exact:true})).toHaveAttribute('aria-pressed','true');
  }
  await page.getByRole('button',{name:'Dimensions',exact:true}).click();
  await expect(page.locator('.viewer-dimension').first()).toBeHidden();
  await page.getByRole('button',{name:'Grid',exact:true}).click();
  await expect(page.getByRole('button',{name:'Dimensions',exact:true})).toHaveAttribute('aria-pressed','false');
  await page.getByRole('button',{name:'Dimensions',exact:true}).click();
  await expect(page.locator('.viewer-dimension').first()).toBeVisible();
  await load('second.stl',50);
  await page.getByRole('button',{name:'Previous file',exact:true}).click();
  await expect(page.getByRole('combobox',{name:'Selected file'})).toContainText('ascii.stl');
  await expect(page.locator('.viewer-dimension').filter({hasText:'W 20.00 mm'})).toBeVisible();
  await page.getByRole('button',{name:'Next file',exact:true}).click();
  await expect(page.locator('.viewer-dimension').filter({hasText:'W 50.00 mm'})).toBeVisible();
  await page.getByRole('button',{name:'Fullscreen',exact:true}).click();
  await expect(page.getByRole('button',{name:'Exit fullscreen'})).toBeVisible();
  expect(await page.evaluate(() => !!document.fullscreenElement)).toBe(true);
  const canvas = page.locator('canvas').first();
  const before = await canvas.boundingBox();
  await page.getByRole('button',{name:'Exit fullscreen'}).click();
  await page.setViewportSize({width:390,height:844});
  await expect.poll(async () => (await canvas.boundingBox())!.width).toBeLessThanOrEqual(390);
  expect(before!.height).toBeGreaterThan(100);
  await expect(page.getByRole('button',{name:'Fullscreen',exact:true})).toBeVisible();
  await page.locator('input[type=file]').first().setInputFiles({name:'broken.stl',mimeType:'application/octet-stream',buffer:Buffer.from('solid empty\nendsolid empty')});
  await expect(page.getByText(/Invalid STL:/)).toBeVisible();
  await expect(page.locator('.viewer-dimension').filter({hasText:'W 50.00 mm'})).toBeVisible();
  await page.getByRole('button',{name:'About',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Senior AI Engineer',exact:true})).toBeVisible();
});

test('dropping a collection STL on the workspace opens its 3D preview', async ({page}) => {
  await page.goto('/');
  const filePath = '/singapore-products/pineapple-tart-clicker/pineapple-tart-clicker.stl';
  const transfer = await page.evaluateHandle(async path => {
    const response = await fetch(path);
    if (!response.ok) throw Error('Missing STL fixture');
    const data = new DataTransfer();
    data.items.add(new File([await response.blob()], 'pineapple-tart.stl'));
    return data;
  }, filePath);
  const target = page.getByRole('heading', {name: 'Drop an STL to view it in 3D'});
  await target.dispatchEvent('dragover', {dataTransfer: transfer});
  await target.dispatchEvent('drop', {dataTransfer: transfer});
  await expect(page.getByRole('combobox', {name: 'Selected file'}).locator('option:checked')).toHaveText('pineapple-tart.stl');
  await expect(page.locator('.viewer-dimension').filter({hasText:'W 81.72 mm'})).toBeVisible();
});

test('gallery opens its product in the workspace and survives refresh', async ({page}) => {
  await page.goto('/singapore-gallery');
  await page.getByRole('link', {name:'Open Pineapple Tart Keycap Clicker in print workspace'}).click();
  const width = page.locator('.viewer-dimension').filter({hasText:'W 81.72 mm'});
  await expect(width).toBeVisible();
  await page.reload();
  await expect(width).toBeVisible();
  await expect(page.getByRole('combobox',{name:'Selected file'}).locator('option:checked')).toHaveText('pineapple-tart-clicker.stl');
  await page.getByRole('link', {name: 'Back to collection'}).click();
  await expect(page).toHaveURL(/\/singapore-gallery#pineapple-tart-clicker$/);
  const card = page.getByRole('article', {name: 'Pineapple Tart Keycap Clicker'});
  await expect(card).toBeFocused();
  await expect(card).toBeInViewport();
});

test('settings controls stay reachable without overlapping the viewer', async ({ page }) => {
  await page.goto('/');
  const toggle = page.getByRole('button', { name: 'Settings', exact: true });
  const viewer = page.getByTestId('inspection-viewer');
  await toggle.click();
  await expect(toggle).toHaveAttribute('aria-expanded', 'true');
  if (page.viewportSize()!.width >= 1024) {
    const panel = await page.locator('#slicer-settings').first().locator(':scope > div').boundingBox();
    expect(panel!.x + panel!.width).toBeLessThanOrEqual((await viewer.boundingBox())!.x);
  } else {
    await expect(viewer).toBeHidden();
  }
  await page.getByRole('button', { name: /TPU/ }).click();
  await page.getByRole('button', { name: 'Save All Settings' }).click();
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem('selectedProfiles')!).material)).toBe('TPU');
  await toggle.click();
  await expect(viewer).toBeInViewport();
});


test('original dumpling has colour downloads and opens in the workspace', async ({ page }) => {
  await page.goto('/singapore-gallery#mini-dumpling-clicker');
  const card = page.getByRole('article', { name: 'Mini Dumpling Keycap Clicker' });
  await expect(card).toBeInViewport();
  await expect(card.locator('iframe')).toHaveAttribute('src', '/singapore-products/mini-dumpling-clicker/viewer.html');
  await expect(card.getByRole('link', { name: /multipart 3MF/ })).toHaveAttribute('href', '/singapore-products/mini-dumpling-clicker/mini-dumpling-clicker.3mf');
  await expect(card.getByRole('link', { name: /separate STL parts/ })).toHaveAttribute('href', '/singapore-products/mini-dumpling-clicker/mini-dumpling-stl-parts.zip');
  await expect(card.getByRole('link', { name: /MakerWorld/ })).toHaveCount(0);
  await expect(page.getByRole('article')).toHaveCount(19);
  await card.getByRole('link', { name: /Open .* in print workspace/ }).click();
  await expect(page.getByRole('combobox', { name: 'Selected file' }).locator('option:checked')).toHaveText('mini-dumpling-clicker.stl');
  await expect(page.locator('.viewer-dimension').filter({hasText:'W 79.97 mm'})).toBeVisible();
  await page.getByRole('link', { name: 'Back to collection' }).click();
  await expect(page).toHaveURL(/#mini-dumpling-clicker$/);
  await expect(card).toBeFocused();
  await expect(card).toBeInViewport();
});


test('drink keychains have downloads and open the matching STL', async ({ page }) => {
  const drinks = [
    ['kopi-drink-keychain', 'Kopi Drink Keychain'],
    ['teh-drink-keychain', 'Teh Drink Keychain'],
    ['bandung-drink-keychain', 'Bandung Drink Keychain'],
    ['cola-can-keychain', 'Cola Can Keychain'],
    ['root-beer-can-keychain', 'Root Beer Can Keychain'],
  ];
  for (const [id, title] of drinks) {
    await page.goto(`/singapore-gallery#${id}`);
    const card = page.getByRole('article', { name: title, exact: true });
    await expect(card).toBeInViewport();
    await expect(card.locator('iframe')).toHaveAttribute('src', `/singapore-products/${id}/viewer.html`);
    await expect(card.getByRole('link', { name: `Download ${title} multipart 3MF` })).toHaveAttribute('href', `/singapore-products/${id}/${id}.3mf`);
    await expect(card.locator('.sg-description, .sg-print-note, .sg-badge')).toHaveCount(0);
    await card.getByRole('link', { name: `Open ${title} in print workspace` }).click();
    await expect(page.getByRole('combobox', { name: 'Selected file' }).locator('option:checked')).toHaveText(`${id}.stl`);
    await expect(page.locator('.viewer-dimension').first()).toBeVisible();
    await page.getByRole('link', { name: 'Back to collection' }).click();
    await expect(card).toBeFocused();
    await expect(card).toBeInViewport();
  }
});

test('mood lamps have parts download and open the assembled STL', async ({ page }) => {
  for (const [id, title] of [['rib-bulb-lamp', 'Rib Bulb Mood Lamp'], ['soft-twist-lamp', 'Soft Twist Mood Lamp'], ['rib-column-lamp', 'Rib Column Mood Lamp']]) {
    await page.goto(`/singapore-gallery#${id}`);
    const card = page.getByRole('article', { name: title, exact: true });
    await expect(card).toBeInViewport();
    await expect(card.locator('iframe')).toHaveAttribute('src', `/singapore-products/${id}/viewer.html`);
    await expect(card.getByRole('link', { name: `Download ${title} separate STL parts` })).toHaveAttribute('href', `/singapore-products/${id}/${id}-parts.zip`);
    await card.getByRole('link', { name: `Open ${title} in print workspace` }).click();
    await expect(page.getByRole('combobox', { name: 'Selected file' }).locator('option:checked')).toHaveText(`${id}.stl`);
    await expect(page.locator('.viewer-dimension').first()).toBeVisible();
  }
});

test('shophouse clicker has colour downloads and opens in the workspace', async ({ page }) => {
  await page.goto('/singapore-gallery#shophouse-clicker');
  const card = page.getByRole('article', { name: 'Shophouse Keycap Clicker' });
  await expect(card).toBeInViewport();
  await expect(card.locator('iframe')).toHaveAttribute('src', '/singapore-products/shophouse-clicker/viewer.html');
  await expect(card.getByRole('link', { name: /multipart 3MF/ })).toHaveAttribute('href', '/singapore-products/shophouse-clicker/shophouse-clicker.3mf');
  await expect(card.getByRole('link', { name: /separate STL parts/ })).toHaveAttribute('href', '/singapore-products/shophouse-clicker/shophouse-stl-parts.zip');
  await card.getByRole('link', { name: /Open .* in print workspace/ }).click();
  await expect(page.getByRole('combobox', { name: 'Selected file' }).locator('option:checked')).toHaveText('shophouse-clicker.stl');
  await expect(page.locator('.viewer-dimension').first()).toBeVisible();
});

test('merlion clicker has colour downloads and opens in the workspace', async ({ page }) => {
  await page.goto('/singapore-gallery#merlion-clicker');
  const card = page.getByRole('article', { name: 'Merlion Keycap Clicker' });
  await expect(card).toBeInViewport();
  await expect(card.locator('iframe')).toHaveAttribute('src', '/singapore-products/merlion-clicker/viewer.html');
  await expect(card.getByRole('link', { name: /multipart 3MF/ })).toHaveAttribute('href', '/singapore-products/merlion-clicker/merlion-clicker.3mf');
  await expect(card.getByRole('link', { name: /separate STL parts/ })).toHaveAttribute('href', '/singapore-products/merlion-clicker/merlion-stl-parts.zip');
  await card.getByRole('link', { name: /Open .* in print workspace/ }).click();
  await expect(page.getByRole('combobox', { name: 'Selected file' }).locator('option:checked')).toHaveText('merlion-clicker.stl');
  await expect(page.locator('.viewer-dimension').first()).toBeVisible();
});
