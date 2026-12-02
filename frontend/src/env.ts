import { defineEnvVars } from '@sveltejs/kit/env';

// Read when the server starts, not at build time: docker-compose.yml sets them.
export const variables = defineEnvVars({
	BACKEND_URL: {
		description: 'The backend; /api, /swagger and /openapi.json are forwarded there.',
		schema: (value) => (value || 'http://localhost:8000').replace(/\/$/, '')
	},
	TRUSTED_PROXIES: {
		description:
			'Reverse proxies whose X-Forwarded-For is believed: addresses or CIDR ranges, comma-separated.',
		schema: (value) => value ?? ''
	}
});
