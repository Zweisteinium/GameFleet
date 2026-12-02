<script lang="ts">
	import type { Snippet } from 'svelte';
	import Icon from './Icon.svelte';

	interface Props {
		title: string;
		onClose: () => void;
		children: Snippet;
	}

	let { title, onClose, children }: Props = $props();
</script>

<svelte:window onkeydown={(e) => e.key === 'Escape' && onClose()} />

<div
	class="fixed inset-0 z-50 grid place-items-center overflow-y-auto bg-black/40 p-4"
	role="presentation"
	onclick={(e) => e.target === e.currentTarget && onClose()}
>
	<div
		class="card rise my-auto w-full max-w-lg p-5 shadow-pop"
		role="dialog"
		aria-modal="true"
		aria-label={title}
		tabindex="-1"
	>
		<div class="mb-4 flex items-center justify-between">
			<h2 class="text-base font-semibold">{title}</h2>
			<button class="btn-ghost btn-icon h-8 w-8" onclick={onClose} aria-label="Close">
				<Icon name="x" size={16} />
			</button>
		</div>
		{@render children()}
	</div>
</div>
