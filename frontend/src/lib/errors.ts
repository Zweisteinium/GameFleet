/**
 * The message of a failed API call as the backend wrote it: FastAPI's `detail` text, an object's `message`
 * (port conflicts) or the validation errors. Anything else, or no answer at all, gives the fallback.
 */
export function apiError(err: unknown, fallback: string): string {
	const detail = (err as { error?: { detail?: unknown } } | null)?.error?.detail;
	if (typeof detail === 'string' && detail.trim()) return detail;
	if (Array.isArray(detail)) {
		const messages = detail
			.map((item) => item?.msg)
			.filter((msg) => typeof msg === 'string' && msg);
		if (messages.length) return messages.join('; ');
	}
	const message = (detail as { message?: unknown } | null)?.message;
	if (typeof message === 'string' && message.trim()) return message;
	return fallback;
}
