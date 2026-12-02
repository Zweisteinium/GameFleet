<script lang="ts" module>
	const SIZES = { sm: 'h-5 w-5', md: 'h-8 w-8', lg: 'h-10 w-10', xl: 'h-12 w-12' };
</script>

<script lang="ts">
	interface Props {
		size?: keyof typeof SIZES;
		message?: string;
	}

	let { size = 'md', message }: Props = $props();
</script>

<div class="flex items-center justify-center gap-3 text-ink-2">
	<div
		class={['animate-spin rounded-full border-2 border-line-2 border-t-accent', SIZES[size]]}
	></div>
	{#if message}
		<span class="text-sm font-medium">{message}</span>
	{/if}
</div>
