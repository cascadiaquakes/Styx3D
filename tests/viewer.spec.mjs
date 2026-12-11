import { test, expect } from '@playwright/test';
import { once } from 'node:events';
import { spawn } from 'node:child_process';
import { mkdtempSync, existsSync, readFileSync, writeFileSync, renameSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createServer } from 'node:http';

let host, temp, url, staticServer, output = '';
test.beforeAll(async () => {
  temp = mkdtempSync(join(tmpdir(), 'styx3d-browser-'));
  const ready = join(temp, 'ready.json');
  host = spawn(process.env.QGIS_PYTHON || 'python3', ['tests/browser_host.py', ready], {
    env: { ...process.env, QT_QPA_PLATFORM: 'offscreen', PYTHONUNBUFFERED: '1' }
  });
  host.stdout.on('data', data => { output += data; });
  host.stderr.on('data', data => { output += data; });
  host.on('error', error => { output += error; });
  await expect.poll(() => existsSync(ready), { timeout: 30000, message: 'QGIS host must start; see test output' }).toBe(true);
  url = JSON.parse(readFileSync(ready, 'utf8')).url;
  staticServer = createServer((req, res) => {
    try {
      const path = join(temp, 'web-export', req.url === '/' ? 'index.html' : req.url);
      const ext = path.split('.').pop();
      res.setHeader('Content-Type', { js: 'text/javascript', json: 'application/json', css: 'text/css', html: 'text/html', png: 'image/png' }[ext] || 'application/octet-stream');
      res.end(readFileSync(path));
    } catch { res.writeHead(404); res.end(); }
  });
  await new Promise(resolve => staticServer.listen(0, '127.0.0.1', resolve));
});
test.afterAll(async () => {
  if (staticServer) await new Promise(resolve => staticServer.close(resolve));
  if (host && host.exitCode === null) {
    const exited = once(host, 'exit');
    host.kill('SIGTERM');
    await exited;
  }
  if (temp) rmSync(temp, { recursive: true, force: true });
  if (output.includes('Traceback')) throw new Error(output);
});

test('terrain, cross-section texture, earthquakes, refresh and reconnect', async ({ page }) => {
  const errors = [];
  page.on('pageerror', e => { errors.push(e.message); console.log('PAGE ERROR', e.message); });
  page.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
  await page.goto(url);
  const loaded = async () => {
    await expect.poll(() => page.evaluate(() => {
      if (!globalThis.app?.scene) return [];
      return Object.values(app.scene.mapLayers).filter(l => l.objectGroup.children.length).map(l => l.properties.name).sort();
    }), { timeout: 30000 }).toEqual(['Cross-section', 'Earthquakes', 'Geologic map', 'Topography']);
    await page.waitForFunction(() => !preview.isDataLoading && !app.loadingManager.isLoading);
  };
  await loaded().catch(e => { throw new Error(e.message + '\n' + output + '\n' + errors.join('\n')); });
  await expect(page.getByRole('button', { name: 'Layers & scene settings (QGIS)' })).toBeVisible();
  await expect(page.locator('#viewer-empty')).toBeHidden();
  // The browser must offer a way to bring the Qt layer controls forward.
  await page.getByRole('button', { name: 'Layers & scene settings (QGIS)' }).click();
  const controls = join(temp, 'ready.controls');
  await expect.poll(() => existsSync(controls)).toBe(true);
  expect(JSON.parse(readFileSync(controls, 'utf8')).visible).toBe(true);
  const result = await page.evaluate(() => {
    const layer = Object.values(app.scene.mapLayers).find(l => l.properties.name === 'Cross-section');
    let mesh;
    layer.objectGroup.traverse(obj => { if (obj.isMesh) mesh = obj; });
    const uv = Array.from(mesh.geometry.attributes.uv.array);
    mesh.geometry.computeBoundingBox();
    const bounds = mesh.geometry.boundingBox;
    const origin = app.scene.userData.origin;
    const terrain = Object.values(app.scene.mapLayers).find(l => l.properties.name === 'Topography').boundingBox();
    const map = Object.values(app.scene.mapLayers).find(l => l.properties.name === 'Geologic map').boundingBox();
    app.render(true);
    const gl = app.renderer.getContext();
    const pixels = new Uint8Array(gl.drawingBufferWidth * gl.drawingBufferHeight * 4);
    gl.readPixels(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    return {
      uv, textureWidth: mesh.material.map.image.width,
      mapBounds: [map.min.x + origin.x, map.min.y + origin.y, map.max.x + origin.x, map.max.y + origin.y],
      terrainMin: [terrain.min.x + origin.x, terrain.min.y + origin.y],
      terrainMax: [terrain.max.x + origin.x, terrain.max.y + origin.y],
      worldMin: bounds.min.toArray().map((n, i) => n + [origin.x, origin.y, origin.z][i]),
      worldMax: bounds.max.toArray().map((n, i) => n + [origin.x, origin.y, origin.z][i]),
      triangles: app.renderer.info.render.triangles,
      nonempty: pixels.some((n, i) => i % 4 !== 3 && n !== 0),
      exportPresent: typeof globalThis.exportScene === 'function',
      animationPresent: 'animation' in app
    };
  });
  expect(result.textureWidth).toBe(32);
  expect(result.mapBounds).toEqual([500010, 6000010, 500090, 6000070]);
  expect(result.terrainMin[0]).toBeGreaterThanOrEqual(499970);
  expect(result.terrainMin[1]).toBeGreaterThanOrEqual(5999970);
  expect(result.terrainMax[0]).toBeLessThanOrEqual(500130);
  expect(result.terrainMax[1]).toBeLessThanOrEqual(6000130);
  expect(result.terrainMax[0] - result.terrainMin[0]).toBeGreaterThan(140);
  expect(result.worldMin).toEqual([500000, 6000020, 0]);
  expect(result.worldMax).toEqual([500100, 6000020, 60]);
  expect(result.uv.every(Number.isFinite)).toBe(true);
  expect(new Set(result.uv).size).toBeGreaterThan(1);
  expect(result.triangles).toBeGreaterThan(0);
  expect(result.nonempty).toBe(true);
  expect(result.exportPresent).toBe(true);
  expect(result.animationPresent).toBe(false);
  // The toolbar offers PNG capture.
  await expect(page.locator('[data-export="glb"], [data-export="gltf"]')).toHaveCount(0);
  for (const format of ['png']) {
    const downloading = page.waitForEvent('download');
    await page.locator(`[data-export="${format}"]`).click();
    const download = await downloading;
    expect(download.suggestedFilename()).toBe(`Styx3D.${format}`);
    const bytes = readFileSync(await download.path());
    expect(bytes.length).toBeGreaterThan(100);
    expect(bytes.subarray(1, 4).toString()).toBe('PNG');
    expect(bytes.readUInt32BE(16)).toBe(960);
  }
  const command = (action) => {
    const path = join(temp, 'ready.command');
    writeFileSync(path + '.tmp', JSON.stringify({ action }));
    renameSync(path + '.tmp', path);
  };
  const sectionUV = () => page.evaluate(() => {
    const layer = Object.values(app.scene.mapLayers).find(l => l.properties.name === 'Cross-section');
    let mesh;
    layer.objectGroup.traverse(obj => { if (obj.isMesh) mesh = obj; });
    return mesh ? Array.from(mesh.geometry.attributes.uv.array) : [];
  });
  command('drapeMap');
  await expect.poll(() => page.evaluate(() => {
    const layer = Object.values(app.scene.mapLayers).find(l => l.properties.name === 'Geologic map');
    const bounds = layer.boundingBox();
    let offset = false;
    layer.objectGroup.traverse(obj => { if (obj.isMesh) offset = obj.material.polygonOffset; });
    return { elevation: bounds.min.z + app.scene.userData.origin.z, offset };
  })).toEqual({ elevation: 5, offset: true });
  command('hide');
  await expect.poll(sectionUV).toEqual([]);
  command('show');
  await expect.poll(sectionUV).toEqual(result.uv);
  command('closeControls');
  await expect.poll(() => JSON.parse(readFileSync(controls, 'utf8')).visible).toBe(false);
  expect(JSON.parse(readFileSync(controls, 'utf8')).listening).toBe(true);
  command('reverse');
  const reversed = result.uv.map((n, i) => i % 2 ? n : 1 - n);
  await expect.poll(sectionUV).toEqual(reversed);
  await expect(page).not.toHaveTitle(/DISCONNECTED/);
  await page.getByRole('button', { name: 'Layers & scene settings (QGIS)' }).click();
  await expect.poll(() => JSON.parse(readFileSync(controls, 'utf8')).visible).toBe(true);
  // Exercise picking/camera controls and layer visibility through the actual renderer.
  await page.evaluate(() => {
    const layer = Object.values(app.scene.mapLayers).find(l => l.properties.name === 'Earthquakes');
    app.cameraAction.zoomToLayer(layer);
    layer.visible = false;
    app.render(true);
    layer.visible = true;
  });
  const navigated = page.waitForEvent('load');
  command('refresh');
  await navigated;
  await loaded();
  await expect.poll(sectionUV).toEqual(reversed);
  await page.reload();
  await loaded();
  await page.screenshot({ path: 'tests/output/live-viewer.png' });
  command('hideAll');
  await expect(page.locator('#viewer-empty')).toBeVisible();
  command('show');
  await expect(page.locator('#viewer-empty')).toBeHidden();
  // The archive uses a separate static server and must never connect to QGIS.
  const standalone = await page.context().newPage();
  standalone.on('pageerror', e => errors.push(e.message));
  standalone.on('websocket', () => errors.push('Export unexpectedly opened a WebSocket'));
  await standalone.goto(`http://127.0.0.1:${staticServer.address().port}/`);
  await expect.poll(() => standalone.evaluate(() => Object.values(globalThis.app?.scene?.mapLayers || {}).map(l => l.properties.name).sort())).toEqual(['Cross-section', 'Earthquakes', 'Geologic map', 'Topography']);
  await standalone.waitForFunction(() => !app.loadingManager.isLoading);
  expect(await standalone.evaluate(() => {
    let mesh;
    Object.values(app.scene.mapLayers).find(l => l.properties.name === 'Cross-section').objectGroup.traverse(o => { if (o.isMesh) mesh = o; });
    app.render(true);
    return { texture: mesh.material.map.image.width, triangles: app.renderer.info.render.triangles };
  })).toEqual({ texture: 32, triangles: expect.any(Number) });
  await standalone.getByRole('button', { name: 'Layers', exact: true }).click();
  await expect(standalone.locator('#layerpanel')).toBeVisible();
  await standalone.close();
  expect(errors).toEqual([]);
});
