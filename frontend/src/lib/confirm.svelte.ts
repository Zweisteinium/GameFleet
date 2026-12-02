/**
 * In-app window.confirm(): `await confirmDialog({...})` resolves to true or false. ConfirmDialog.svelte in the
 * root layout renders it.
 */
export interface ConfirmOptions {
	title: string;
	message: string;
	/** Extra line in muted text, for consequences and side notes. */
	note?: string;
	confirmLabel?: string;
	/** For a second question whose "no" still goes on (keep instead of delete). Escape answers it too. */
	cancelLabel?: string;
	/** "danger" for actions that remove something or disconnect players. */
	tone?: 'primary' | 'danger';
}

export const pendingConfirm = $state<{ options: ConfirmOptions | null }>({ options: null });

let settle: ((answer: boolean) => void) | null = null;

export function confirmDialog(options: ConfirmOptions): Promise<boolean> {
	settle?.(false); // A second question replaces an unanswered one.
	pendingConfirm.options = options;
	return new Promise((resolve) => (settle = resolve));
}

export function answerConfirm(answer: boolean) {
	pendingConfirm.options = null;
	settle?.(answer);
	settle = null;
}
