<script lang="ts">
	import Skeleton from './Skeleton.svelte';

	/** Placeholder of a settings form: label and field pairs in the form's two columns. */
	let { fields = 8 }: { fields?: number } = $props();
</script>

<div class="grid gap-x-6 gap-y-4 sm:grid-cols-2" aria-hidden="true">
	{#each { length: fields }, i}
		<div class="space-y-2">
			<Skeleton class="block h-3 {i % 3 === 0 ? 'w-28' : i % 3 === 1 ? 'w-20' : 'w-32'}" />
			<Skeleton class="block h-9 w-full" />
		</div>
	{/each}
</div>
