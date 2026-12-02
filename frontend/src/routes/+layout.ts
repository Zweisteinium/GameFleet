import { checkSession } from '#lib/auth.svelte.ts';

// Client-only SPA. No page renders before the session is known.
export const ssr = false;
export const prerender = false;

export const load = () => checkSession();
