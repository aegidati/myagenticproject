import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
    plugins: [react()],
    resolve: {
        alias: {
            '@saas/shared-types': path.resolve(__dirname, '../packages/shared-types/index.ts'),
            '@saas/api-client': path.resolve(__dirname, '../packages/api-client/index.ts'),
            '@saas/ui-kit': path.resolve(__dirname, '../packages/ui-kit/index.tsx'),
            '@saas/auth-shared': path.resolve(__dirname, '../packages/auth-shared/index.ts'),
            '@': path.resolve(__dirname, './src'),
        },
    },
    server: {
        port: 5173,
        open: true,
    },
    build: {
        outDir: 'dist',
        sourcemap: true,
    },
})
