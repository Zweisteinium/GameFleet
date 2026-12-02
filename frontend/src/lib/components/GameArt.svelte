<script lang="ts">
	import type { ClassValue } from 'svelte/elements';
	import type { GameServerType } from '#lib/api/Api.ts';
	import { gameArtUrl, gameLabel, hasIconArt } from '#lib/games.ts';

	interface Props {
		game: GameServerType;
		kind?: 'poster' | 'hero';
		/** Base64 PNG advertised by the server itself (Minecraft). Shown full width inside the poster frame. */
		serverIcon?: string | null;
		class?: ClassValue;
	}

	let { game, kind = 'poster', serverIcon = null, class: className }: Props = $props();

	const iconSrc = $derived(
		serverIcon
			? serverIcon.startsWith('data:')
				? serverIcon
				: `data:image/png;base64,${serverIcon}`
			: null
	);
	// Square icons (server icons, Minecraft's block art) are framed. Posters fill the slot.
	const framed = $derived(iconSrc !== null || (kind === 'poster' && hasIconArt(game)));
	const src = $derived(iconSrc ?? gameArtUrl(game, kind));
	const label = $derived(gameLabel(game));

	// Per source, so a reused instance (another server, a new icon) tries the new image.
	let failedSrc = $state<string | null>(null);
	const failed = $derived(failedSrc === src);

	// Deterministic hue per game for the fallback tile.
	const hue = $derived([...game].reduce((h, ch) => (h * 31 + ch.charCodeAt(0)) % 360, 7));
	const initials = $derived(
		label
			.replace(/\(.*?\)/g, '')
			.split(/[\s:]+/)
			.filter(Boolean)
			.slice(0, 2)
			.map((w) => w[0]?.toUpperCase())
			.join('')
	);
</script>

{#if failed}
	<div
		class={['grid place-items-center font-semibold text-white', className]}
		style="background: linear-gradient(145deg, hsl({hue} 60% 45%), hsl({(hue + 40) % 360} 65% 30%))"
		aria-label={label}
	>
		{initials}
	</div>
{:else if framed}
	<!-- The icon spans the full width. A blurred copy fills the rest of the 2:3 frame above and below it. -->
	<div class={['relative overflow-hidden', className]} aria-label={label}>
		<img
			{src}
			alt=""
			aria-hidden="true"
			class="absolute inset-0 h-full w-full scale-150 object-cover opacity-70 blur-md"
		/>
		<div class="absolute inset-0 bg-black/10"></div>
		<img
			{src}
			alt={label}
			class="image-pixelated absolute inset-x-0 top-1/2 w-full -translate-y-1/2"
			onerror={() => (failedSrc = src)}
		/>
	</div>
{:else}
	<img
		{src}
		alt={label}
		loading="lazy"
		decoding="async"
		class={['object-cover', className]}
		onerror={() => (failedSrc = src)}
	/>
{/if}

<style>
	.image-pixelated {
		image-rendering: pixelated;
	}
</style>
