<script lang="ts">
	import { serverPage } from '#lib/serverPage.svelte.ts';
	import { peekCompose, prefetchServerFiles } from '#lib/serverFiles.ts';
	import ServerSettings from '#lib/components/ServerSettings.svelte';
	import SettingsPanel from '#lib/components/SettingsPanel.svelte';

	const ctx = serverPage();
	// Both requests start now (the panels pick them up), not one after the other.
	prefetchServerFiles(ctx.server.id);
	// null until the compose file was read. A server without one gets the settings-file form.
	let compose = $state<boolean | null>(peekCompose(ctx.server.id)?.supported ?? null);
</script>

<svelte:head><title>Settings · {ctx.server.name} · GameFleet</title></svelte:head>

<div class="space-y-5">
	{#if compose !== false}
		<ServerSettings
			server={ctx.server}
			running={ctx.running}
			playersOnline={ctx.liveInfo?.players_online ?? null}
			onRecreate={ctx.recreate}
			onRestart={() => ctx.power('restart')}
			onLoaded={(info) => (compose = info.supported)}
		/>
	{:else}
		<SettingsPanel
			server={ctx.server}
			running={ctx.running}
			onRestart={() => ctx.power('restart')}
		/>
	{/if}
</div>
