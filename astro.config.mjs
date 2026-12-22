// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// Muse Klubas — statinė svetainė, talpinama Cloudflare Pages (0 €).
// Domenas museklubas.lt nupirktas 2026-12-22.
export default defineConfig({
  site: 'https://museklubas.lt',
  trailingSlash: 'always',
  integrations: [sitemap()],
  build: {
    inlineStylesheets: 'auto',
  },
});
