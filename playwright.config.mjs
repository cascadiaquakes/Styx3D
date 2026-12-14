import { defineConfig } from '@playwright/test';
const browserName = process.env.STYX3D_BROWSER || 'chromium';
export default defineConfig({
  testDir: './tests', testMatch: '*.spec.mjs', workers: 1, timeout: 60000,
  outputDir: './tests/output/playwright',
  use: { browserName, viewport: { width: 960, height: 720 },
    launchOptions: browserName === 'chromium' ? { executablePath: process.env.CHROMIUM_PATH || undefined,
      args: process.platform === 'darwin' ? ['--use-angle=metal'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }
      : browserName === 'firefox' && process.platform === 'linux' ? {
        // Permit Mesa software WebGL on CI machines without a GPU.
        firefoxUserPrefs: { 'webgl.force-enabled': true, 'webgl.forbid-software': false }
      } : {}
  }
});
