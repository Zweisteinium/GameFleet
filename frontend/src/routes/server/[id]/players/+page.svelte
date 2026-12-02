<script lang="ts">
	import { untrack } from 'svelte';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/ApiService.ts';
	import type { PlayerEntry, PlayerLists } from '#lib/api/Api.ts';
	import { confirmDialog } from '#lib/confirm.svelte.ts';
	import { apiError } from '#lib/errors.ts';
	import { serverPage } from '#lib/serverPage.svelte.ts';
	import Icon from '#lib/components/Icon.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';

	type ListName = 'whitelist' | 'ops' | 'banned';

	const LISTS: { list: ListName; title: string; icon: string; add: string; empty: string }[] = [
		{
			list: 'whitelist',
			title: 'Whitelist',
			icon: 'user-check',
			add: 'Add',
			empty: 'Nobody is on the whitelist.'
		},
		{
			list: 'ops',
			title: 'Operators',
			icon: 'shield',
			add: 'Add',
			empty: 'No operators.'
		},
		{ list: 'banned', title: 'Banned', icon: 'user-x', add: 'Ban', empty: 'Nobody is banned.' }
	];
	const NAME = /^[A-Za-z0-9_]{1,16}$/;

	const ctx = serverPage();
	const server = $derived(ctx.server);

	let lists = $state<PlayerLists | null>(null);
	let loadError = $state<string | null>(null);
	let error = $state<string | null>(null);
	let busy = $state<string | null>(null);
	let names = $state<Record<ListName, string>>({ whitelist: '', ops: '', banned: '' });

	async function load() {
		try {
			lists = (await api.serverId.getPlayerLists(server.id)).data;
			loadError = null;
		} catch (err) {
			loadError = apiError(err, 'Could not read the player lists.');
		}
	}

	async function change(list: ListName, action: 'add' | 'remove', name: string) {
		if (busy) return;
		if (list === 'banned' && action === 'add') {
			const go = await confirmDialog({
				title: 'Ban player',
				message: `Ban ${name} from "${server.name}"?`,
				note: lists?.running ? 'If they are online, they are kicked at once.' : undefined,
				confirmLabel: 'Ban',
				tone: 'danger'
			});
			if (!go) return;
		}
		busy = `${list}:${action}:${name}`;
		error = null;
		try {
			lists = (await api.serverId.changePlayerList(server.id, { list, action, name })).data;
			if (action === 'add') names[list] = '';
		} catch (err) {
			const what = list === 'ops' ? 'operators' : list === 'banned' ? 'ban list' : list;
			error = apiError(err, `Could not change the ${what}.`);
		} finally {
			busy = null;
		}
	}

	function submit(event: SubmitEvent, list: ListName) {
		event.preventDefault();
		const name = names[list].trim();
		if (NAME.test(name)) change(list, 'add', name);
	}

	function detail(list: ListName, entry: PlayerEntry): string | null {
		if (list === 'ops' && entry.level != null) return `level ${entry.level}`;
		if (list === 'banned')
			return [
				entry.reason,
				entry.expires && entry.expires !== 'forever' ? `until ${entry.expires}` : null
			]
				.filter(Boolean)
				.join(' · ');
		return null;
	}

	const serverId = $derived(server.id);
	$effect(() => {
		if (serverId) untrack(() => load());
	});
</script>

<svelte:head><title>Players · {server.name} · GameFleet</title></svelte:head>

<div class="space-y-5">
	<section class="card p-5">
		<h2 class="section-title"><Icon name="users" size={16} class="text-ink-3" />Players</h2>
		{#if lists}
			<p class="hint mt-1">
				{lists.running
					? 'The server is running: changes go through its console and apply at once, like the in-game commands.'
					: 'The server is stopped: changes are written to whitelist.json, ops.json and banned-players.json and apply when it starts.'}
			</p>
		{:else if !loadError}
			<Skeleton class="mt-2 block h-3 w-80 max-w-full" />
		{/if}

		{#if lists?.whitelist_enabled === false}
			<p class="notice tone-warn mt-4">
				<Icon name="alert" size={16} class="mt-0.5 shrink-0" />
				<span>
					The whitelist is off, so anyone can join. Turn it on under <a
						class="underline"
						href={resolve('/server/[id]/settings', { id: server.id })}
					>
						Settings
					</a>.
				</span>
			</p>
		{/if}
		{#each lists?.warnings ?? [] as warning (warning)}
			<p class="notice tone-warn mt-4">
				<Icon name="info" size={16} class="mt-0.5 shrink-0" />{warning}
			</p>
		{/each}
		{#if error || loadError}
			<p class="notice tone-bad mt-4">
				<Icon name="alert" size={16} class="mt-0.5 shrink-0" />{error ?? loadError}
			</p>
		{/if}
		{#if lists && !lists.supported}
			<p class="mt-4 text-sm text-ink-2">{lists.reason}</p>
		{/if}
	</section>

	{#if !lists && !loadError}
		<div class="grid gap-5 lg:grid-cols-3" aria-hidden="true">
			{#each LISTS as l (l.list)}
				<div class="card space-y-3 p-5">
					<Skeleton class="block h-4 w-24" />
					<Skeleton class="block h-9 w-full" />
					<Skeleton class="block h-4 w-32" /><Skeleton class="block h-4 w-28" />
				</div>
			{/each}
		</div>
	{:else if lists?.supported}
		<div class="rise grid gap-5 lg:grid-cols-3">
			{#each LISTS as l (l.list)}
				{@const entries = lists[l.list] ?? []}
				{@const name = names[l.list].trim()}
				{@const valid = NAME.test(name)}
				<section class="card flex flex-col p-5">
					<h3 class="section-title">
						<Icon name={l.icon} size={16} class="text-ink-3" />{l.title}
						<span class="text-sm font-normal text-ink-3">({entries.length})</span>
					</h3>
					<form class="mt-3 flex gap-2" onsubmit={(e) => submit(e, l.list)}>
						<label class="sr-only" for="add-{l.list}">Player name for {l.title}</label>
						<input
							id="add-{l.list}"
							class="input"
							placeholder="Player name"
							autocomplete="off"
							spellcheck="false"
							maxlength="16"
							bind:value={names[l.list]}
						/>
						<button
							class="{l.list === 'banned' ? 'btn-danger' : 'btn-outline'} shrink-0"
							disabled={busy !== null || !valid}
						>
							{busy?.startsWith(`${l.list}:add:`) ? 'Adding…' : l.add}
						</button>
					</form>
					{#if name && !valid}
						<p class="hint mt-1.5">Letters, digits and _ only, at most 16.</p>
					{/if}
					{#if entries.length === 0}
						<p class="hint mt-4">{l.empty}</p>
					{:else}
						<ul class="mt-3 divide-y divide-line">
							{#each entries as entry (entry.name)}
								{@const info = detail(l.list, entry)}
								<li class="flex items-center gap-3 py-2">
									<div class="min-w-0 flex-1">
										<p class="truncate text-sm font-medium">{entry.name}</p>
										{#if info}<p class="hint truncate">{info}</p>{/if}
									</div>
									<button
										class="btn-ghost btn-icon btn-sm h-7 w-7 text-ink-3 hover:text-bad"
										title="Remove {entry.name}"
										aria-label="Remove {entry.name} from {l.title}"
										disabled={busy !== null}
										onclick={() => change(l.list, 'remove', entry.name)}
									>
										<Icon
											name={busy === `${l.list}:remove:${entry.name}` ? 'refresh' : 'x'}
											size={14}
											class={busy === `${l.list}:remove:${entry.name}` ? 'animate-spin' : ''}
										/>
									</button>
								</li>
							{/each}
						</ul>
					{/if}
				</section>
			{/each}
		</div>
	{/if}
</div>
