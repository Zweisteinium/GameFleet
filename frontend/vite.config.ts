import adapter from '@sveltejs/adapter-node';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

// The dev server forwards backend paths like the Node server does (src/hooks.server.ts).
const backend = process.env.BACKEND_URL || 'http://localhost:8000';

export default defineConfig({
	plugins: [
		tailwindcss(),
		sveltekit({
			preprocess: vitePreprocess(),
			// Node server that serves the client-only app (ssr is off in the root layout) and forwards
			// backend requests to BACKEND_URL (src/hooks.server.ts), so the browser only talks to one origin.
			adapter: adapter({ out: 'build' }),

			// Content-Security-Policy, sent with every page. SvelteKit adds hashes for its own inline bootstrap
			// script, so injected scripts do not run: a cross-site scripting bug cannot read the session token.
			// Styles stay 'unsafe-inline' for style attributes (MOTD colours, bars); they cannot run code.
			csp: {
				mode: 'hash',
				directives: {
					'default-src': ['self'],
					'script-src': ['self'],
					'style-src': ['self', 'unsafe-inline', 'https://fonts.googleapis.com'],
					'font-src': ['self', 'https://fonts.gstatic.com'],
					// Modpack icons and game art come from other hosts (Modrinth, Steam); server favicons are data: URLs.
					'img-src': ['self', 'data:', 'https:'],
					'connect-src': ['self'],
					'object-src': ['none'],
					'base-uri': ['self'],
					'form-action': ['self'],
					'frame-ancestors': ['none']
				}
			}
		})
	],
	server: {
		proxy: { '/api': backend, '/swagger': backend, '/openapi.json': backend }
	}
});
