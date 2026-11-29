import { cpSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { defineConfig } from '@playwright/test'

const root = mkdtempSync(join(tmpdir(), 'iamscope-pages-'))
cpSync('dist', join(root, 'portfolio'), { recursive: true })
process.on('exit', () => rmSync(root, { recursive: true, force: true }))

export default defineConfig({
  testDir: './tests',
  use: {
    baseURL: 'http://127.0.0.1:4173/portfolio/',
    launchOptions: { executablePath: process.env.IAMSCOPE_CHROMIUM },
  },
  webServer: {
    command: 'python3 -m http.server 4173 --bind 127.0.0.1',
    cwd: root,
    url: 'http://127.0.0.1:4173/portfolio/',
  },
})
