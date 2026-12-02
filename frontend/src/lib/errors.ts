/**
 * The message of a failed API call, as the backend wrote it: FastAPI's `detail` as text, an object with a
 * `message` (port conflicts), or a list of validation errors. Anything else, and a request that never got an
 * answer, gives the fallback.
 */
export function apiError(err: unknown, fallback: string): string {
	const detail = (err as { error?: { detail?: unknown } })?.error?.detail;
	if (typeof detail === 'string' && detail.trim()) return detail;
	if (Array.isArray(detail)) {
		const messages = detail
			.map((item) => (typeof item?.msg === 'string' ? item.msg : null))
			.filter((m): m is string => Boolean(m));
		if (messages.length) return messages.join('; ');
	}
	const message = (detail as { message?: unknown } | null)?.message;
	if (typeof message === 'string' && message.trim()) return message;
	return fallback;
}
