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
			// Serves the client-only app and proxies the backend, so the browser talks to one origin.
			adapter: adapter({ out: 'build' }),
			// Hashes admit only SvelteKit's own inline bootstrap, so injected scripts cannot read the token.
			// Inline styles stay allowed for style attributes (MOTD colours, bars); they run no code.
			csp: {
				mode: 'hash',
				directives: {
					'default-src': ['self'],
					'script-src': ['self'],
					'style-src': ['self', 'unsafe-inline', 'https://fonts.googleapis.com'],
					'font-src': ['self', 'https://fonts.gstatic.com'],
					// Modpack icons and game art come from Modrinth and Steam; server favicons are data: URLs.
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
