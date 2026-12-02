<script lang="ts">
	import { apiError } from '#lib/errors.ts';
	import { untrack } from 'svelte';
	import { api } from '#lib/api/ApiService.ts';
	import type { ConfigInfo, GameServerPublic, SettingValue } from '#lib/api/Api.ts';
	import { confirmDialog } from '#lib/confirm.svelte.ts';
	import { loadConfig, peekConfig, rememberConfig } from '#lib/serverFiles.ts';
	import Icon from './Icon.svelte';
	import SettingField from './SettingField.svelte';
	import SettingsSkeleton from './SettingsSkeleton.svelte';

	interface Props {
		server: GameServerPublic;
		running: boolean;
		/** Restart the container after a change. The page owns the power buttons. */
		onRestart: () => Promise<boolean>;
	}

	/** The settings file as a form, for servers without a compose file (ServerSettings covers those). */
	let { server, running, onRestart }: Props = $props();

	// The last answer shows at once. `load()` replaces it with a fresh one.
	let info = $state<ConfigInfo | null>(peekConfig(untrack(() => server.id)) ?? null);
	let loadError = $state<string | null>(null);
	let error = $state<string | null>(null);
	// Edited values by key. Only keys in here are sent.
	let edits = $state<Record<string, string | number | boolean>>({});
	let saving = $state(false);
	let restartNeeded = $state(false);
	let restarting = $state(false);

	const settings = $derived(info?.settings ?? []);
	const dirty = $derived(Object.keys(edits).length > 0);
	// ARK rewrites its files on shutdown: they can only change while it is stopped.
	const stoppedOnly = $derived(Boolean(info?.edit_when_stopped) && running);
	const groups = $derived.by(() => {
		const byGroup: Record<string, SettingValue[]> = {};
		for (const s of settings) (byGroup[s.group ?? 'General'] ??= []).push(s);
		return Object.entries(byGroup);
	});

	async function load() {
		try {
			info = await loadConfig(server.id);
			loadError = null;
		} catch (err) {
			loadError = apiError(err, 'Could not read the configuration of this server.');
		}
	}

	function current(s: SettingValue): string | number | boolean | null {
		return s.key in edits ? edits[s.key] : (s.value ?? null);
	}

	function set(s: SettingValue, value: string | number | boolean) {
		if (value === (s.value ?? (s.type === 'bool' ? false : ''))) delete edits[s.key];
		else edits[s.key] = value;
	}

	async function save() {
		saving = true;
		error = null;
		const values = { ...edits };
		try {
			const result = (await api.serverId.updateSettings(server.id, { values })).data;
			info = result;
			rememberConfig(server.id, result);
			// A field edited again during the save stays edited.
			for (const [key, value] of Object.entries(values))
				if (edits[key] === value) delete edits[key];
			restartNeeded = true;
		} catch (err) {
			error = apiError(err, 'Could not save the settings.');
		} finally {
			saving = false;
		}
	}

	async function restart() {
		const go = await confirmDialog({
			title: 'Restart server',
			message: `Restart "${server.name}" to apply the new settings?`,
			note: 'Players will be disconnected.',
			confirmLabel: 'Restart',
			tone: 'danger'
		});
		if (!go) return;
		restarting = true;
		error = null;
		try {
			if (await onRestart()) restartNeeded = false;
		} catch (err) {
			error = apiError(err, 'Could not restart the server.');
		} finally {
			restarting = false;
		}
	}

	// Loads once per server: a refreshed server object with the same id is no reason to read again.
	const serverId = $derived(server.id);
	$effect(() => {
		if (serverId) untrack(() => load());
	});
</script>

<section class="card p-5">
	<div class="mb-4 flex flex-wrap items-center justify-between gap-3">
		<h2 class="section-title">
			<Icon name="sliders" size={16} class="text-ink-3" />Settings
			{#if info?.settings_file}
				<span class="font-mono text-xs font-normal text-ink-3">{info.settings_file}</span>
			{/if}
		</h2>
		{#if info?.supported && dirty && !stoppedOnly}
			<div class="flex items-center gap-2">
				<button class="btn-ghost btn-sm" onclick={() => (edits = {})} disabled={saving}>
					Discard
				</button>
				<button class="btn-primary btn-sm" onclick={save} disabled={saving}>
					<Icon name="save" size={14} />{saving ? 'Saving…' : `Save ${Object.keys(edits).length}`}
				</button>
			</div>
		{/if}
	</div>

	{#if stoppedOnly}
		<p class="notice tone-accent mb-4">
			<Icon name="info" size={16} class="mt-0.5 shrink-0" />{info?.edit_when_stopped}
		</p>
	{/if}
	{#if error || loadError}
		<p class="notice tone-bad mb-4">
			<Icon name="alert" size={16} class="mt-0.5 shrink-0" />{error ?? loadError}
		</p>
	{/if}

	{#if restartNeeded}
		<div class="notice tone-warn mb-4 items-center">
			<Icon name="info" size={16} class="shrink-0" />
			<span class="flex-1">
				{running
					? 'Saved. The server reads its settings on start, so restart it to apply them.'
					: 'Saved. The new settings apply when the server starts.'}
			</span>
			{#if running}
				<button class="btn-outline btn-sm" onclick={restart} disabled={restarting}>
					<Icon name="rotate-cw" size={14} class={restarting ? 'animate-spin' : ''} />Restart now
				</button>
			{/if}
		</div>
	{/if}

	{#if !info}
		{#if !loadError}<SettingsSkeleton fields={6} />{/if}
	{:else if !info.supported}
		<p class="text-sm text-ink-2">{info.reason}</p>
	{:else if settings.length === 0}
		<p class="hint">This game keeps its settings in files only; edit them under Files.</p>
	{:else}
		<div class="rise space-y-5">
			{#each groups as [group, items] (group)}
				<div>
					{#if groups.length > 1}<p class="caption mb-2">{group}</p>{/if}
					<div class="grid gap-x-6 gap-y-3 sm:grid-cols-2">
						{#each items as s (s.key)}
							<SettingField
								id="cfg-{s.key}"
								label={s.label}
								type={s.type}
								value={current(s)}
								options={s.options ?? []}
								description={s.description ?? ''}
								edited={s.key in edits}
								disabled={s.locked != null || s.env_override != null || stoppedOnly}
								note={s.env_override
									? `Set by ${s.env_override} in the container, which rewrites it on every start.`
									: (s.locked ?? null)}
								placeholder={current(s) == null ? 'game default' : ''}
								multiline={s.key === 'motd' || s.key === 'MessageOfTheDay/Message'}
								motd={s.key === 'motd' && server.game === 'minecraft'}
								onchange={(v) => set(s, v)}
							/>
						{/each}
					</div>
				</div>
			{/each}
		</div>
	{/if}
</section>
