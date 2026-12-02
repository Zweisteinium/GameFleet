<script lang="ts">
	import { untrack } from 'svelte';
	import { api } from '#lib/api/ApiService.ts';
	import type {
		ComposeInfo,
		ComposeSetting,
		ConfigInfo,
		GameServerPublic,
		SettingValue
	} from '#lib/api/Api.ts';
	import { confirmDialog } from '#lib/confirm.svelte.ts';
	import { apiError } from '#lib/errors.ts';
	import {
		loadCompose,
		loadConfig,
		peekCompose,
		peekConfig,
		rememberCompose,
		rememberConfig
	} from '#lib/serverFiles.ts';
	import Icon from './Icon.svelte';
	import SettingField from './SettingField.svelte';
	import SettingsSkeleton from './SettingsSkeleton.svelte';
	import Skeleton from './Skeleton.svelte';

	/**
	 * The settings of a compose server in one form. Each field is saved where its value lives: in the
	 * compose file (the image writes it into the settings file on every start, so compose wins) or in the
	 * settings file itself (kept across starts; in-game commands change it there too). A key compose sets
	 * whose file value differs was changed in game: the next start would undo that, so it offers to keep the
	 * game's value or to hand the key over to the file.
	 */

	type Value = string | number | boolean;

	interface Entry {
		/** `env:<VAR>` or `file:<key>`: the key of an edit. */
		id: string;
		source: 'compose' | 'file';
		label: string;
		type: string;
		options: string[];
		description: string;
		group: string;
		value: Value | null;
		compose?: ComposeSetting;
		file?: SettingValue;
		disabled: boolean;
		note: string | null;
		placeholder: string;
		multiline: boolean;
		motd: boolean;
	}

	interface Props {
		server: GameServerPublic;
		running: boolean;
		playersOnline: number | null;
		/** `docker compose up -d`; the layout handles port conflicts. False when nothing ran. */
		onRecreate: () => Promise<boolean>;
		/** Restart the container so it reads the settings file again. */
		onRestart: () => Promise<boolean>;
		/** Told whether the server has a compose file, so the page can fall back to the file form. */
		onLoaded?: (info: ComposeInfo) => void;
	}

	let { server, running, playersOnline, onRecreate, onRestart, onLoaded }: Props = $props();

	// The last answers show at once; load() replaces them with fresh ones.
	let compose = $state<ComposeInfo | null>(peekCompose(untrack(() => server.id)) ?? null);
	let config = $state<ConfigInfo | null>(peekConfig(untrack(() => server.id)) ?? null);
	let loadError = $state<string | null>(null);
	let error = $state<string | null>(null);
	let edits = $state<Record<string, Value>>({});
	let saving = $state(false);
	let recreating = $state(false);
	let restarting = $state(false);
	let restartNeeded = $state(false);
	let busyDrift = $state<string | null>(null);
	let ignored = $state<Record<string, string>>({});

	const fileName = $derived(config?.settings_file?.split('/').pop() ?? 'settings file');
	// ARK rewrites its files on shutdown: they can only change while it is stopped.
	const fileLocked = $derived(Boolean(config?.edit_when_stopped) && running);

	const entries = $derived.by(() => {
		if (!compose?.supported) return [];
		const fileSettings = config?.supported ? (config.settings ?? []) : [];
		const byKey = new Map(fileSettings.map((f) => [f.key, f]));
		// Local to this computation and rebuilt on every change: no reactivity of its own needed.
		// eslint-disable-next-line svelte/prefer-svelte-reactivity
		const used = new Set<string>();
		const list: Entry[] = [];
		for (const s of compose.settings ?? []) {
			// Player lists live in their files (the Players tab); compose only gets them when it has them.
			if (PLAYER_LISTS.has(s.env) && server.game === 'minecraft' && !s.in_compose) continue;
			const f = s.file_key ? byKey.get(s.file_key) : undefined;
			if (f) used.add(f.key);
			// A mirrored key compose leaves alone lives in the file; without a file yet compose takes it.
			if (f && !s.in_compose) list.push(fileEntry(f, s));
			else list.push(composeEntry(s));
		}
		for (const f of fileSettings) if (!used.has(f.key)) list.push(fileEntry(f));
		return list;
	});
	const groups = $derived.by(() => {
		const byGroup: Record<string, Entry[]> = {};
		for (const e of entries) (byGroup[e.group] ??= []).push(e);
		return Object.entries(byGroup);
	});
	const drifted = $derived(
		entries.filter((e) => e.compose?.drift && ignored[e.compose.env] !== driftKey(e.compose))
	);
	const dirty = $derived(Object.keys(edits).length > 0);
	const usesDotenv = $derived(compose?.settings?.some((s) => s.env_file) ?? false);
	const pendingLabels = $derived(
		(compose?.pending ?? []).map(
			(env) => compose?.settings?.find((s) => s.env === env)?.label ?? env
		)
	);

	const PLAYER_LISTS = new Set(['WHITELIST', 'OPS']);

	function composeEntry(s: ComposeSetting): Entry {
		const shown = s.value ?? (s.type === 'bool' ? false : null);
		return {
			id: `env:${s.env}`,
			source: 'compose',
			label: s.label,
			type: s.type,
			options: s.options ?? [],
			description: s.description ?? '',
			group: s.group || 'General',
			value: shown,
			compose: s,
			disabled: s.readonly != null,
			note:
				s.readonly ??
				(PLAYER_LISTS.has(s.env) && server.game === 'minecraft'
					? 'Added to the list again on every start. Manage players under Players; empty this to leave them to the file.'
					: null),
			placeholder:
				s.type === 'secret'
					? s.is_set
						? '•••••••• (type to replace)'
						: 'not set'
					: s.value == null
						? 'image default'
						: '',
			multiline: s.multiline ?? false,
			motd: s.motd ?? false
		};
	}

	function fileEntry(f: SettingValue, mirrored?: ComposeSetting): Entry {
		const motd = f.key === 'motd' && server.game === 'minecraft';
		return {
			id: `file:${f.key}`,
			source: 'file',
			label: f.label,
			type: f.type,
			// A value the list does not know (old versions write difficulty as a number) stays selectable.
			options:
				f.type === 'enum' && typeof f.value === 'string' && !(f.options ?? []).includes(f.value)
					? [...(f.options ?? []), f.value]
					: (f.options ?? []),
			description: f.description ?? '',
			group: mirrored?.group || f.group || 'General',
			value: f.value ?? (f.type === 'bool' ? false : null),
			file: f,
			disabled: f.locked != null || f.env_override != null || fileLocked,
			note: f.env_override
				? `Still set by ${f.env_override} in the running container; recreate it to hand the key over.`
				: (f.locked ?? null),
			placeholder: f.value == null ? 'game default' : '',
			multiline: mirrored?.multiline ?? (motd || f.key === 'MessageOfTheDay/Message'),
			motd: mirrored?.motd ?? motd
		};
	}

	const SOURCE_TITLE = {
		compose:
			'Set in the compose file: the image writes it into the settings file on every start, so this value wins.',
		file: 'Kept in the settings file across starts; in-game commands change it there too.'
	};
	function sourceTag(e: Entry) {
		return e.source === 'compose'
			? { label: 'compose', title: SOURCE_TITLE.compose }
			: { label: fileName, title: SOURCE_TITLE.file };
	}

	function current(e: Entry): Value | null {
		return e.id in edits ? edits[e.id] : e.value;
	}

	function set(e: Entry, value: Value) {
		if (value === (e.value ?? '')) delete edits[e.id];
		else edits[e.id] = value;
	}

	function shown(value: unknown): string {
		if (typeof value === 'string') return value.includes('\n') ? 'another text' : `"${value}"`;
		if (typeof value === 'boolean') return value ? 'on' : 'off';
		return String(value);
	}

	// ---- loading and saving ----

	const IGNORED_KEY = (id: string) => `gamefleet:drift-ignored:${id}`;
	const driftKey = (s: ComposeSetting) => `${String(s.value)}|${String(s.file_value)}`;

	function loadIgnored(id: string): Record<string, string> {
		try {
			return JSON.parse(localStorage.getItem(IGNORED_KEY(id)) ?? '{}') ?? {};
		} catch {
			return {};
		}
	}

	async function load(fresh = false) {
		const known = untrack(() => compose);
		if (known) onLoaded?.(known);
		const [c, f] = await Promise.allSettled([
			loadCompose(server.id, fresh),
			loadConfig(server.id, fresh)
		]);
		if (c.status === 'fulfilled') {
			compose = c.value;
			loadError = null;
			onLoaded?.(c.value);
		} else loadError = apiError(c.reason, 'Could not read the compose file of this server.');
		// The file part is a bonus: without it the compose settings still work.
		if (f.status === 'fulfilled') config = f.value;
	}

	async function save() {
		if (saving) return;
		saving = true;
		error = null;
		const composeValues: Record<string, Value> = {};
		const fileValues: Record<string, Value> = {};
		for (const [id, value] of Object.entries(edits)) {
			if (id.startsWith('env:')) composeValues[id.slice(4)] = value;
			else fileValues[id.slice(5)] = value;
		}
		try {
			if (Object.keys(composeValues).length) {
				compose = (await api.serverId.updateComposeSettings(server.id, { values: composeValues }))
					.data;
				rememberCompose(server.id, compose);
				for (const env of Object.keys(composeValues)) delete edits[`env:${env}`];
			}
			if (Object.keys(fileValues).length) {
				config = (await api.serverId.updateSettings(server.id, { values: fileValues })).data;
				rememberConfig(server.id, config);
				edits = {};
				restartNeeded = true;
				// The compose view shows the file's values too (drift): read it again.
				compose = await loadCompose(server.id, true);
			}
		} catch (err) {
			error = apiError(err, 'Could not save the settings.');
		} finally {
			saving = false;
		}
	}

	async function keepGameValue(e: Entry) {
		const s = e.compose!;
		busyDrift = s.env;
		error = null;
		try {
			compose = (
				await api.serverId.updateComposeSettings(server.id, {
					values: { [s.env]: s.file_value ?? null }
				})
			).data;
			rememberCompose(server.id, compose);
		} catch (err) {
			error = apiError(err, `Could not change ${s.label}.`);
		} finally {
			busyDrift = null;
		}
	}

	async function handOver(e: Entry) {
		const s = e.compose!;
		const go = await confirmDialog({
			title: 'Hand over to the file',
			message: `Remove ${s.env} from the compose file? ${s.label} then stays as ${fileName} has it, and in-game changes to it are kept.`,
			note: 'It takes effect when the container is recreated.',
			confirmLabel: 'Hand over'
		});
		if (!go) return;
		busyDrift = s.env;
		error = null;
		try {
			compose = (await api.serverId.updateComposeSettings(server.id, { values: { [s.env]: null } }))
				.data;
			rememberCompose(server.id, compose);
		} catch (err) {
			error = apiError(err, `Could not remove ${s.env}.`);
		} finally {
			busyDrift = null;
		}
	}

	function ignore(e: Entry) {
		const s = e.compose!;
		// Until either value changes; a new difference shows again.
		ignored = { ...ignored, [s.env]: driftKey(s) };
		try {
			localStorage.setItem(IGNORED_KEY(server.id), JSON.stringify(ignored));
		} catch {
			// Only a convenience: without storage the notice comes back on the next visit.
		}
	}

	async function recreate() {
		const online = playersOnline ?? 0;
		const go = await confirmDialog({
			title: running ? 'Recreate server' : 'Apply and start',
			message: running
				? `Recreate "${server.name}" with the new settings? It stops, saves and starts again.`
				: `Create the container of "${server.name}" with the new settings and start it?`,
			note:
				online > 0
					? `${online} player${online === 1 ? ' is' : 's are'} online and will be disconnected.`
					: undefined,
			confirmLabel: running ? 'Recreate' : 'Start',
			tone: running ? 'danger' : 'primary'
		});
		if (!go || recreating) return;
		recreating = true;
		error = null;
		try {
			if (await onRecreate()) {
				restartNeeded = false;
				await load(true);
			}
		} catch (err) {
			error = apiError(err, 'Could not recreate the container.');
		} finally {
			recreating = false;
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
		if (!go || restarting) return;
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
		if (!serverId) return;
		untrack(() => {
			ignored = loadIgnored(serverId);
			load();
		});
	});
</script>

<section class="card p-5">
	<div class="mb-4 flex flex-wrap items-center justify-between gap-3">
		<div class="min-w-0">
			<h2 class="section-title">
				<Icon name="sliders" size={16} class="text-ink-3" />Server settings
			</h2>
			{#if !compose && !loadError}
				<Skeleton class="mt-2 block h-3 w-72 max-w-full" />
			{:else if compose?.file}
				<p class="hint mt-1 max-w-3xl">
					<span class="font-mono">compose</span>: set in
					<span class="font-mono">{compose.file}</span>{#if usesDotenv}
						(or its <span class="font-mono">.env</span>){/if} and written into the game's settings on
					every start, so it wins.
					{#if config?.settings_file}
						<span class="font-mono">{fileName}</span>: kept in the file, where in-game commands
						change it too.
					{/if}
				</p>
			{/if}
		</div>
		{#if dirty}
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

	{#if error || loadError}
		<p class="notice tone-bad mb-4">
			<Icon name="alert" size={16} class="mt-0.5 shrink-0" />{error ?? loadError}
		</p>
	{/if}

	{#if drifted.length}
		<p class="notice tone-warn mb-4">
			<Icon name="alert" size={16} class="mt-0.5 shrink-0" />
			<span>
				Changed in game: {drifted.map((e) => e.label).join(', ')}. The next start sets
				{drifted.length === 1 ? 'it' : 'them'} back to the compose value; choose below what to keep.
			</span>
		</p>
	{/if}

	{#if compose?.pending?.length}
		<div class="notice tone-warn mb-4 items-center">
			<Icon name="info" size={16} class="shrink-0" />
			<span class="flex-1">
				Not applied yet: {pendingLabels.join(', ')}. They take effect when the container is
				recreated (Restart does that too).
			</span>
			<button class="btn-outline btn-sm" onclick={recreate} disabled={recreating || dirty}>
				<Icon name="rotate-cw" size={14} class={recreating ? 'animate-spin' : ''} />{recreating
					? 'Recreating…'
					: running
						? 'Recreate now'
						: 'Apply and start'}
			</button>
		</div>
	{:else if restartNeeded}
		<div class="notice tone-warn mb-4 items-center">
			<Icon name="info" size={16} class="shrink-0" />
			<span class="flex-1">
				{running
					? `Saved. The server reads ${fileName} on start, so restart it to apply the changes.`
					: 'Saved. The changes apply when the server starts.'}
			</span>
			{#if running}
				<button class="btn-outline btn-sm" onclick={restart} disabled={restarting}>
					<Icon name="rotate-cw" size={14} class={restarting ? 'animate-spin' : ''} />Restart now
				</button>
			{/if}
		</div>
	{/if}

	{#if fileLocked}
		<p class="notice tone-accent mb-4">
			<Icon name="info" size={16} class="mt-0.5 shrink-0" />{config?.edit_when_stopped}
		</p>
	{/if}

	{#if !compose}
		{#if !loadError}<SettingsSkeleton />{/if}
	{:else if !compose.supported}
		<p class="text-sm text-ink-2">{compose.reason}</p>
	{:else if !entries.length}
		<p class="hint">GameFleet knows no settings for this image; edit the compose file in Files.</p>
	{:else}
		<div class="rise space-y-5">
			{#each groups as [group, items] (group)}
				<div>
					{#if groups.length > 1}<p class="caption mb-2">{group}</p>{/if}
					<div class="grid gap-x-6 gap-y-3 sm:grid-cols-2">
						{#each items as e (e.id)}
							{#snippet drift()}
								{#if e.compose && drifted.includes(e)}
									{@const s = e.compose}
									<div
										class="mt-2 rounded-[var(--radius-control)] border border-warn/40 bg-warn/5 p-2.5"
									>
										<p class="text-xs text-ink-2">
											Changed in game: {fileName} has <strong>{shown(s.file_value)}</strong>. The
											next start sets it back to {shown(s.value)}.
										</p>
										<div class="mt-2 flex flex-wrap gap-1.5">
											<button
												class="btn-outline btn-sm"
												onclick={() => keepGameValue(e)}
												disabled={busyDrift !== null || s.readonly != null}
												title="Write the game's value into the compose file"
											>
												Keep {shown(s.file_value)}
											</button>
											<button
												class="btn-outline btn-sm"
												onclick={() => handOver(e)}
												disabled={busyDrift !== null || s.env_file != null || s.readonly != null}
												title={s.env_file
													? `Set in ${s.env_file}; remove it there.`
													: `Remove ${s.env} from the compose file; ${fileName} keeps the value`}
											>
												Hand over to {fileName}
											</button>
											<button class="btn-ghost btn-sm" onclick={() => ignore(e)}>Ignore</button>
										</div>
									</div>
								{/if}
							{/snippet}
							<SettingField
								id={e.id.replace(':', '-')}
								label={e.label}
								type={e.type}
								value={current(e)}
								options={e.options}
								description={e.description}
								edited={e.id in edits}
								disabled={e.disabled}
								note={e.note}
								placeholder={e.placeholder}
								multiline={e.multiline}
								motd={e.motd}
								source={sourceTag(e)}
								extra={drift}
								onchange={(v) => set(e, v)}
							/>
						{/each}
					</div>
				</div>
			{/each}
		</div>
	{/if}
</section>
