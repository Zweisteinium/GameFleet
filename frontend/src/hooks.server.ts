import type { RequestEvent } from '@sveltejs/kit';
import type { Handle } from '@sveltejs/kit/hooks';
import { BACKEND_URL, TRUSTED_PROXIES } from '$app/env/private';
import { BlockList, isIP } from 'node:net';

// Served by the backend and proxied, so the browser needs no backend address.
const BACKEND_PATHS = ['/api/', '/swagger', '/openapi.json'];

const SECURITY_HEADERS = {
	'X-Content-Type-Options': 'nosniff',
	'X-Frame-Options': 'DENY',
	'Referrer-Policy': 'same-origin',
	'Permissions-Policy': 'camera=(), microphone=(), geolocation=()'
};

// Hop-by-hop headers belong to the incoming connection. Node's fetch rejects some (Expect from curl).
const HOP_HEADERS = ['host', 'expect', 'connection', 'keep-alive', 'transfer-encoding', 'upgrade'];

function family(ip: string): 'ipv4' | 'ipv6' | undefined {
	const version = isIP(ip);
	return version === 4 ? 'ipv4' : version === 6 ? 'ipv6' : undefined;
}

// Only these proxies' X-Forwarded-For is believed. From anyone else the connection's address counts.
const TRUSTED = new BlockList();
for (const entry of TRUSTED_PROXIES.split(',')) {
	const [address, bits] = entry.split('/').map((part) => part.trim());
	const type = family(address);
	if (!type) continue;
	if (bits === undefined) TRUSTED.addAddress(address, type);
	// Number('') is 0: a stray "/" would trust every address.
	else if (/^\d+$/.test(bits)) TRUSTED.addSubnet(address, Number(bits), type);
}

const plain = (ip: string) => ip.trim().replace(/^::ffff:(?=\d+\.\d+\.\d+\.\d+$)/i, '');

function trusted(ip: string): boolean {
	const type = family(ip);
	return type !== undefined && TRUSTED.check(ip, type);
}

/** The browser's address: the connection's, or through trusted proxies the last hop they did not add. */
function clientAddress(event: RequestEvent): string {
	let peer: string;
	try {
		peer = plain(event.getClientAddress());
	} catch {
		return '';
	}
	if (!trusted(peer)) return peer;
	const hops = (event.request.headers.get('x-forwarded-for') ?? '').split(',').map(plain);
	for (const hop of hops.toReversed()) {
		if (!isIP(hop)) break;
		if (!trusted(hop)) return hop;
	}
	return peer;
}

function secured(response: Response): Response {
	for (const [name, value] of Object.entries(SECURITY_HEADERS)) response.headers.set(name, value);
	return response;
}

export const handle: Handle = async ({ event, resolve }) => {
	const { pathname, search } = event.url;
	if (!BACKEND_PATHS.some((path) => pathname.startsWith(path)))
		return secured(await resolve(event));

	const headers = new Headers(event.request.headers);
	for (const name of HOP_HEADERS) headers.delete(name);
	// The backend limits sign-in attempts per browser address and believes this header only from here.
	headers.delete('x-gamefleet-client');
	const client = clientAddress(event);
	if (client) headers.set('x-gamefleet-client', client);
	let response: Response;
	try {
		response = await fetch(BACKEND_URL + pathname + search, {
			method: event.request.method,
			headers,
			body: event.request.body,
			// @ts-expect-error Node's fetch needs duplex for streamed request bodies.
			duplex: 'half',
			redirect: 'manual'
		});
	} catch (error) {
		const cause = error instanceof Error ? (error.cause ?? error) : error;
		console.error(`Proxy ${event.request.method} ${pathname} failed:`, cause);
		return secured(Response.json({ detail: 'The backend could not be reached.' }, { status: 502 }));
	}
	// fetch already decoded the body, so the encoding headers no longer match it.
	const out = new Headers(response.headers);
	out.delete('content-encoding');
	out.delete('content-length');
	return secured(new Response(response.body, { status: response.status, headers: out }));
};
