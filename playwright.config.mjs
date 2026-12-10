import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: './tests', testMatch: '*.spec.mjs', workers: 1, timeout: 60000,
  outputDir: './tests/output/playwright',
  use: { browserName: 'chromium', viewport: { width: 960, height: 720 },
    launchOptions: { executablePath: process.env.CHROMIUM_PATH || undefined,
      args: process.platform === 'darwin' ? ['--use-angle=metal'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }
  }
});
