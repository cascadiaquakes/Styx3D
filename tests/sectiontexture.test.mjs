import { test } from 'node:test';
import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { BufferGeometry, Float32BufferAttribute } from 'three';
const bundle = await build({ entryPoints: ['web/src/sectiontexture.ts'], bundle: true, format: 'esm', write: false, external: ['three'] });
// Keep the generated module beside this test so the three package resolves.
import { writeFileSync, unlinkSync } from 'node:fs';
const path = new URL('./.texture-test.mjs', import.meta.url);
writeFileSync(path, bundle.outputFiles[0].text);
const { setBufferGeometryAutoUV } = await import(path.href);
unlinkSync(path);

for (const [name, coords] of [
  ['east-west', [0,0,0, 100,0,0, 100,0,60, 0,0,60]],
  ['north-south', [0,0,0, 0,100,0, 0,100,60, 0,0,60]],
  ['diagonal', [0,0,0, 100,100,0, 100,100,60, 0,0,60]]
]) {
  test(`${name} section spans the image and reverses horizontally`, () => {
    const g = new BufferGeometry();
    g.setAttribute('position', new Float32BufferAttribute(coords, 3));
    setBufferGeometryAutoUV(g);
    assert.deepEqual([...g.attributes.uv.array], [0,0, 1,0, 1,1, 0,1]);
    setBufferGeometryAutoUV(g, true);
    assert.deepEqual([...g.attributes.uv.array], [1,0, 0,0, 0,1, 1,1]);
  });
}
test('degenerate coordinates never generate NaN texture coordinates', () => {
  const g = new BufferGeometry();
  g.setAttribute('position', new Float32BufferAttribute([0,0,0, 0,0,0, 0,0,0], 3));
  setBufferGeometryAutoUV(g);
  assert.ok([...g.attributes.uv.array].every(Number.isFinite));
});
