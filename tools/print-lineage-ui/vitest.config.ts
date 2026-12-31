import { mergeConfig, defineConfig } from 'vitest/config'

import viteConfig from './vite.config'

export default mergeConfig(
  viteConfig,
  defineConfig({
    test: {
      coverage: {
        provider: 'v8',
        reporter: ['text', 'lcov'],
        all: true,
        include: [
          'src/api/lifecycle.ts',
          'src/api/transport.ts',
          'src/components/FileBrowseField.tsx',
          'src/hooks/useFileBrowseRegister.ts',
          'src/pages/PrintLog.tsx',
          'src/pages/ProjectDetail.tsx',
        ],
        thresholds: {
          statements: 95,
          branches: 95,
          functions: 95,
          lines: 95,
        },
        exclude: [
          'postcss.config.js',
          'tailwind.config.js',
          'eslint.config.js',
          'vite.config.ts',
          'vitest.config.ts',
          'public/**',
          'dist/**',
          'src/main.tsx',
          'src/vite-env.d.ts',
        ],
      },
      environment: 'jsdom',
      include: ['src/**/*.{test,spec}.{ts,tsx}'],
      globals: true,
      setupFiles: ['./src/test/setup.ts'],
    },
  }),
)
