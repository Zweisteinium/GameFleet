<script lang="ts">
	import type { LiveServerInfo } from '#lib/api/types.ts';
	import { serverProperties, toneClass } from '#lib/gameinfo.ts';
	import Icon from './Icon.svelte';

	let { info }: { info: LiveServerInfo } = $props();

	const items = $derived(serverProperties(info));
</script>

{#if items.length}
	<ul class="flex flex-wrap gap-1.5" aria-label="Server properties">
		{#each items as item (item.key)}
			<li class="pill {toneClass(item.tone)}" title={item.title}>
				<Icon name={item.icon} size={13} />{item.label}
			</li>
		{/each}
	</ul>
{/if}
