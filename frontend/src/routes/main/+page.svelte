<script lang="ts">
	import { apiError } from '#lib/errors.ts';
	import { onMount } from 'svelte';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/ApiService.ts';
	import { ServerStatus, type DiscoveredContainer, type GameServerPublic } from '#lib/api/Api.ts';
	import { gameLabel } from '#lib/games.ts';
	import { live, restoreLive, refreshServers } from '#lib/live.svelte.ts';
	import { loggedIn } from '#lib/auth.svelte.ts';
	import { loadPref, savePref } from '#lib/prefs.ts';
	import ServerCard from '#lib/components/ServerCard.svelte';
	import ServerForm from '#lib/components/ServerForm.svelte';
	import DiscoveredContainers from '#lib/components/DiscoveredContainers.svelte';
	import LoadingSpinner from '#lib/components/LoadingSpinner.svelte';
	import StatCard from '#lib/components/StatCard.svelte';
	import Toolbar, { type ToolbarState } from '#lib/components/Toolbar.svelte';
	import Modal from '#lib/components/Modal.svelte';
	import Icon from '#lib/components/Icon.svelte';

	const REFRESH_INTERVAL_MS = 30000;
	const DEFAULT_TOOLBAR: ToolbarState = {
		search: '',
		games: [],
		status: 'all',
		sortBy: 'name',
		sortDir: 'asc',
		view: 'grid'
	};

	let loadError = $state<string | null>(null);
	let importError = $state<string | null>(null);
	let gameServers = $state.raw<GameServerPublic[]>([]);
	let loading = $state(true);
	let refreshing = $state(false);
	// 'pick' asks whether to monitor an existing server or deploy a new one.
	let showForm = $state<false | 'pick' | 'existing'>(false);
	let lastRefresh = $state<Date | null>(null);
	let toolbar = $state(loadPref('dashboard', DEFAULT_TOOLBAR));
	let discovered = $state.raw<DiscoveredContainer[]>([]);
	let importing = $state(false);

	/** Visitors get the public servers and no controls. */
	const admin = $derived(loggedIn());
	/** What "Import from Docker" takes: running containers that are certainly game servers. */
	const importable = $derived(
		discovered.filter(
			(item) =>
				!item.server_id &&
				!item.ignored &&
				item.container.state === 'running' &&
				item.detected?.confidence === 'image'
		)
	);

	const infos = $derived(gameServers.map((s) => live.info[s.id]).filter(Boolean));
	const onlineCount = $derived(infos.filter((info) => info.status === ServerStatus.Online).length);
	const offlineCount = $derived(
		infos.filter((info) => info.status === ServerStatus.Offline).length
	);
	const totalPlayers = $derived(
		infos.reduce((total, info) => total + (info.players_online ?? 0), 0)
	);

	const availableGames = $derived(
		[...new Set(gameServers.map((s) => s.game))].sort((a, b) =>
			gameLabel(a).localeCompare(gameLabel(b))
		)
	);

	const STATUS_RANK: Record<string, number> = { online: 0, starting: 1, unknown: 2, offline: 3 };

	const visibleServers = $derived.by(() => {
		const query = toolbar.search.trim().toLowerCase();
		const filtered = gameServers.filter((server) => {
			const info = live.info[server.id];
			if (toolbar.games.length && !toolbar.games.includes(server.game)) return false;
			if (toolbar.status === 'online' && info?.status !== ServerStatus.Online) return false;
			// Same meaning as the Offline count above: starting or not yet checked is neither.
			if (toolbar.status === 'offline' && info?.status !== ServerStatus.Offline) return false;
			if (!query) return true;
			return [
				server.name,
				server.address,
				gameLabel(server.game),
				info?.map_name,
				info?.server_name
			]
				.filter(Boolean)
				.some((text) => String(text).toLowerCase().includes(query));
		});
		const dir = toolbar.sortDir === 'asc' ? 1 : -1;
		return filtered.sort((a, b) => {
			const ia = live.info[a.id];
			const ib = live.info[b.id];
			let cmp = 0;
			switch (toolbar.sortBy) {
				case 'game':
					cmp = gameLabel(a.game).localeCompare(gameLabel(b.game));
					break;
				case 'status':
					cmp =
						(STATUS_RANK[ia?.status ?? 'unknown'] ?? 1) -
						(STATUS_RANK[ib?.status ?? 'unknown'] ?? 1);
					break;
				case 'players':
					cmp = (ib?.players_online ?? -1) - (ia?.players_online ?? -1); // most players first when ascending
					break;
				case 'latency':
					cmp = (ia?.latency ?? Infinity) - (ib?.latency ?? Infinity);
					break;
			}
			return (cmp || a.name.localeCompare(b.name)) * dir;
		});
	});

	async function loadServers() {
		try {
			gameServers = (await api.getServers()).data;
			loadError = null;
		} catch (err) {
			// Kept apart from "no servers": an empty dashboard would suggest the servers are gone.
			loadError = apiError(
				err,
				'The servers could not be loaded. Check that the backend is running.'
			);
		}
	}

	async function loadDiscovered() {
		if (!admin) {
			discovered = [];
			return;
		}
		try {
			const status = (await api.status.getDockerStatus()).data;
			if (!status.available) return;
			discovered = (await api.discovered.getDiscoveredContainers()).data;
		} catch (error) {
			console.error('Docker discovery failed:', error);
		}
	}

	async function importFromDocker() {
		importing = true;
		importError = null;
		try {
			await api.importAll.importAllContainers();
			await onDiscoveryChanged();
		} catch (err) {
			importError = apiError(err, 'Could not import the containers.');
		} finally {
			importing = false;
		}
	}

	async function onDiscoveryChanged() {
		await Promise.all([loadServers(), loadDiscovered()]);
		await refreshLiveInfo();
	}

	async function refreshLiveInfo() {
		refreshing = true;
		try {
			await refreshServers(gameServers.map((s) => s.id));
			lastRefresh = new Date();
		} finally {
			refreshing = false;
		}
	}

	onMount(async () => {
		restoreLive();
		await loadServers();
		loading = false;
		await Promise.all([refreshLiveInfo(), loadDiscovered()]);
	});

	// An effect, not onMount: a timer set after an await would outlive a page left meanwhile.
	$effect(() => {
		if (loading) return;
		const timer = setInterval(refreshLiveInfo, REFRESH_INTERVAL_MS);
		return () => clearInterval(timer);
	});

	// A session that ends (expired token) or starts changes what the backend returns: load it again.
	let loadedAsAdmin: boolean | null = null;
	$effect(() => {
		const now = admin;
		if (loadedAsAdmin !== null && loadedAsAdmin !== now && !loading) onDiscoveryChanged();
		loadedAsAdmin = now;
	});

	$effect(() => {
		savePref('dashboard', $state.snapshot(toolbar));
	});

	async function onServerAdded(server: GameServerPublic) {
		showForm = false;
		gameServers = [...gameServers.filter((s) => s.id !== server.id), server];
		await Promise.all([refreshLiveInfo(), loadDiscovered()]);
	}
</script>

<svelte:head>
	<title>Servers · GameFleet</title>
</svelte:head>

<div class="space-y-5 pt-6">
	<div class="flex flex-wrap items-end justify-between gap-4">
		<div>
			<h1 class="text-2xl font-semibold">Servers</h1>
			<p class="mt-1 text-sm text-ink-2">
				{#if lastRefresh}
					Updated {lastRefresh.toLocaleTimeString()} · refreshes every 30 s
				{:else}
					Fetching live data…
				{/if}
			</p>
		</div>
		<div class="flex items-center gap-2">
			<button
				class="btn-outline"
				onclick={refreshLiveInfo}
				disabled={refreshing}
				aria-label="Refresh now"
			>
				<Icon name="refresh" size={15} class={refreshing ? 'animate-spin' : ''} />
				<span class="hidden sm:inline">Refresh</span>
			</button>
			{#if admin}
				{#if importable.length}
					<button
						class="btn-outline"
						onclick={importFromDocker}
						disabled={importing}
						aria-label="Import from Docker ({importable.length})"
						title="Import the running game-server containers found on this host: {importable
							.map((item) => item.container.name)
							.join(', ')}"
					>
						<Icon name="download" size={15} />
						<span class="hidden sm:inline">
							{importing ? 'Importing…' : `Import from Docker (${importable.length})`}
						</span>
					</button>
				{/if}
				<button class="btn-primary" onclick={() => (showForm = 'pick')}>
					<Icon name="plus" size={15} />
					Add server
				</button>
			{/if}
		</div>
	</div>

	{#if importError}
		<p class="notice tone-bad">
			<Icon name="alert" size={16} class="mt-0.5 shrink-0" />{importError}
		</p>
	{/if}

	{#if loading}
		<div class="py-24">
			<LoadingSpinner size="lg" message="Loading servers…" />
		</div>
	{:else if loadError && gameServers.length === 0}
		<div class="card mx-auto max-w-md px-8 py-14 text-center">
			<Icon name="alert" size={26} class="mx-auto mb-4 text-bad" />
			<h2 class="text-lg font-semibold">Something went wrong</h2>
			<p class="mx-auto mt-2 mb-6 max-w-sm text-sm text-ink-2">{loadError}</p>
			<button class="btn-primary" onclick={onDiscoveryChanged}>
				<Icon name="refresh" size={15} />Try again
			</button>
		</div>
	{:else if gameServers.length === 0 && discovered.length === 0}
		<div class="card mx-auto max-w-md px-8 py-14 text-center">
			<Icon name="server" size={26} class="mx-auto mb-4 text-ink-3" />
			{#if admin}
				<h2 class="text-lg font-semibold">No servers yet</h2>
				<p class="mx-auto mt-2 mb-6 max-w-sm text-sm text-ink-2">
					Add a server to see its status, players and details here. Game servers running in Docker
					on this host are found on their own.
				</p>
				<button class="btn-primary" onclick={() => (showForm = 'pick')}>
					<Icon name="plus" size={15} />
					Add server
				</button>
			{:else}
				<h2 class="text-lg font-semibold">No public servers</h2>
				<p class="mx-auto mt-2 max-w-sm text-sm text-ink-2">
					Nothing is shared publicly yet. Sign in to see and manage every server.
				</p>
			{/if}
		</div>
	{:else}
		<div
			class="card grid grid-cols-2 divide-y divide-line sm:divide-x sm:divide-y-0 lg:grid-cols-4"
		>
			<StatCard icon="server" title="Servers" value={gameServers.length} />
			<StatCard icon="activity" title="Online" value={onlineCount} tone="success" />
			<StatCard
				icon="wifi-off"
				title="Offline"
				value={offlineCount}
				tone={offlineCount ? 'danger' : 'neutral'}
			/>
			<StatCard icon="users" title="Players" value={totalPlayers} tone="accent" />
		</div>

		{#if admin}
			<DiscoveredContainers items={discovered} onChanged={onDiscoveryChanged} />
		{/if}

		<Toolbar bind:state={toolbar} {availableGames} resultCount={visibleServers.length} />

		{#if gameServers.length === 0}
			<div class="py-16 text-center text-sm text-ink-2">
				No servers yet: import one of the containers above, or add a server.
			</div>
		{:else if visibleServers.length === 0}
			<div class="py-16 text-center text-sm text-ink-2">No servers match the current filters.</div>
		{:else}
			<div
				class={toolbar.view === 'list'
					? 'space-y-2'
					: 'grid gap-3 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4'}
			>
				{#each visibleServers as server (server.id)}
					<ServerCard
						{server}
						liveInfo={live.info[server.id]}
						host={live.host[server.id]}
						pending={live.pending[server.id]}
						variant={toolbar.view}
					/>
				{/each}
			</div>
		{/if}
	{/if}
</div>

{#if showForm === 'pick'}
	<Modal title="Add server" onClose={() => (showForm = false)}>
		<div class="grid gap-2 sm:grid-cols-2">
			<a class="card p-4 text-left transition-colors hover:border-line-2" href={resolve('/create')}>
				<Icon name="package" size={20} class="mb-2 text-accent" />
				<p class="text-sm font-semibold">Deploy a new server</p>
				<p class="hint mt-1">Create a game server in Docker on this host from a template.</p>
			</a>
			<button
				class="card p-4 text-left transition-colors hover:border-line-2"
				onclick={() => (showForm = 'existing')}
			>
				<Icon name="globe" size={20} class="mb-2 text-accent" />
				<p class="text-sm font-semibold">Add an existing server</p>
				<p class="hint mt-1">Watch a server by address: yours, a friend's or a public one.</p>
			</button>
		</div>
	</Modal>
{:else if showForm === 'existing'}
	<Modal title="Add an existing server" onClose={() => (showForm = false)}>
		<ServerForm onSaved={onServerAdded} onCancel={() => (showForm = false)} />
	</Modal>
{/if}
