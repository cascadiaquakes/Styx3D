import { test, expect } from '@playwright/test';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

for (const [layout, width, height] of [['desktop', 1100, 850], ['mobile', 390, 844]]) {
  test(`usage guide works offline on ${layout}`, async ({ page }) => {
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('requestfailed', request => errors.push(request.url()));
    await page.route(/^https?:/, route => {
      errors.push('Unexpected network request: ' + route.request().url());
      return route.abort();
    });
    await page.setViewportSize({ width, height });
    const root = process.env.STYX3D_PLUGIN_DIR || process.cwd();
    await page.goto(pathToFileURL(resolve(root, 'web/help/guide/index.html')).href);
    await expect(page.locator('.body h1')).toContainText('Styx3D usage guide');
    await expect(page.locator('.body .controls-reference')).toHaveCount(2);
    const title = await page.locator('.body h1').boundingBox();
    expect(title.y).toBeLessThan(180);
    if (layout === 'desktop') {
      const sidebar = await page.locator('.sphinxsidebar').boundingBox();
      expect(sidebar.x + sidebar.width).toBeLessThanOrEqual(title.x);
    } else {
      await expect(page.locator('.sphinxsidebar')).toBeHidden();
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
    expect(await page.evaluate(() => [...document.images].every(image => image.complete && image.naturalWidth > 0))).toBe(true);
    await page.screenshot({ path: `tests/output/guide-${layout}.png` });
    await page.locator('.body a[href="#cross-sections"]').first().click();
    await expect(page).toHaveURL(/#cross-sections$/);
    await expect(page.locator('#cross-sections + h2')).toBeInViewport();
    await page.screenshot({ path: `tests/output/guide-${layout}-sections.png` });
    expect(errors).toEqual([]);
  });
}
