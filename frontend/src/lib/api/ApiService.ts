import { Api } from './Api';
import { session, clearSession } from '#lib/auth.svelte.ts';

// Same origin: the Node server and the Vite dev server proxy /api to the backend.
export const api = new Api<unknown>({
	customFetch: async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
		const headers = new Headers(init?.headers);
		if (session.token) headers.set('Authorization', `Bearer ${session.token}`);
		// SvelteKit rejects a cross-origin POST, PUT, PATCH or DELETE without Content-Type before the proxy
		// sees it, and over plain http the Node server takes its own origin for https. Body-less calls say
		// JSON, which no form on another site can send.
		const method = (init?.method ?? 'GET').toUpperCase();
		if (init?.body == null && !['GET', 'HEAD'].includes(method) && !headers.has('Content-Type'))
			headers.set('Content-Type', 'application/json');
		const response = await fetch(input, { ...init, headers });
		// An expired or revoked token: drop it so the layout guard sends the user to the login page.
		if (response.status === 401 && session.token) clearSession();
		return response;
	}
});
