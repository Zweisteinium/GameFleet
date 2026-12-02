import { api } from '#lib/api/ApiService.ts';
import type { ComposeInfo, ConfigInfo } from '#lib/api/Api.ts';

/**
 * The compose and settings-file views of a server, shared by the Settings and Files tabs. The last answer
 * shows at once on the next visit while a fresh one loads. Callers at the same time share one request, and
 * hovering a tab starts it early. Kept in memory only: signing out reloads the page.
 */
const values = new Map<string, unknown>();
const inflight = new Map<string, Promise<unknown>>();
// Bumped by every request and save: only the latest may store its answer, never an older state.
const versions = new Map<string, number>();
const fetchedAt = new Map<string, number>();
const PREFETCH_FRESH_MS = 15_000;
const JUST_NOW_MS = 3_000;

const age = (key: string) => Date.now() - (fetchedAt.get(key) ?? 0);

function bump(key: string): number {
	const version = (versions.get(key) ?? 0) + 1;
	versions.set(key, version);
	return version;
}

function load<T>(key: string, fetch: () => Promise<T>, fresh: boolean): Promise<T> {
	if (!fresh) {
		const running = inflight.get(key);
		if (running) return running as Promise<T>;
		// An answer from a moment ago (the prefetch the page started) is fresh enough.
		if (values.has(key) && age(key) < JUST_NOW_MS) return Promise.resolve(values.get(key) as T);
	}
	const version = bump(key);
	const request = fetch()
		.then((value) => {
			if (versions.get(key) === version) {
				values.set(key, value);
				fetchedAt.set(key, Date.now());
			}
			return value;
		})
		.finally(() => {
			if (inflight.get(key) === request) inflight.delete(key);
		});
	inflight.set(key, request);
	return request;
}

function remember(key: string, value: unknown) {
	bump(key);
	values.set(key, value);
	// A request from before the save must not hand its old answer to later callers.
	inflight.delete(key);
}

export const peekCompose = (id: string) => values.get(`compose:${id}`) as ComposeInfo | undefined;
export const peekConfig = (id: string) => values.get(`config:${id}`) as ConfigInfo | undefined;

export function loadCompose(id: string, fresh = false): Promise<ComposeInfo> {
	return load(`compose:${id}`, async () => (await api.serverId.getCompose(id)).data, fresh);
}

export function loadConfig(id: string, fresh = false): Promise<ConfigInfo> {
	return load(`config:${id}`, async () => (await api.serverId.getConfig(id)).data, fresh);
}

export const rememberCompose = (id: string, info: ComposeInfo) => remember(`compose:${id}`, info);
export const rememberConfig = (id: string, info: ConfigInfo) => remember(`config:${id}`, info);

/** Start both requests on a tab hover, unless a recent answer is there. Errors surface where it is used. */
export function prefetchServerFiles(id: string) {
	if (age(`compose:${id}`) >= PREFETCH_FRESH_MS) loadCompose(id).catch(() => {});
	if (age(`config:${id}`) >= PREFETCH_FRESH_MS) loadConfig(id).catch(() => {});
}
