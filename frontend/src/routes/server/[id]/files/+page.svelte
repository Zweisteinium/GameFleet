<script lang="ts">
	import { apiError } from '#lib/errors.ts';
	import { page } from '$app/state';
	import { untrack } from 'svelte';
	import { goto, beforeNavigate } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/ApiService.ts';
	import type { ComposeInfo, ConfigInfo, FileProblem } from '#lib/api/Api.ts';
	import { formatBytes } from '#lib/gameinfo.ts';
	import { confirmDialog } from '#lib/confirm.svelte.ts';
	import { serverPage } from '#lib/serverPage.svelte.ts';
	import { LANGUAGE_LABEL, LINE_COMMENT, languageOf, type Language } from '#lib/highlight.ts';
	import { loadCompose, loadConfig, peekCompose, peekConfig } from '#lib/serverFiles.ts';
	import CodeEditor from '#lib/components/CodeEditor.svelte';
	import Icon from '#lib/components/Icon.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';

	const COMPOSE = 'compose';
	const CHECK_DELAY_MS = 400;
	const LISTED_PROBLEMS = 5;

	interface Entry {
		/** The container path, or COMPOSE. */
		id: string;
		label: string;
		path: string;
		size: number | null;
		language: Language;
	}

	const ctx = serverPage();
	const server = $derived(ctx.server);

	let entries = $state<Entry[] | null>(null);
	let loadError = $state<string | null>(null);
	let open = $state<{ entry: Entry; content: string; original: string } | null>(null);
	/** Id of the file being read. */
	let reading = $state<string | null>(null);
	let saving = $state(false);
	let recreating = $state(false);
	let error = $state<string | null>(null);
	let saved = $state<string | null>(null);
	let problems = $state<FileProblem[]>([]);
	let caret = $state({ line: 1, column: 1 });
	let editor = $state<CodeEditor>();

	const selected = $derived(page.url.searchParams.get('file'));
	const loading = $derived(reading != null);
	const dirty = $derived(open != null && open.content !== open.original);
	const errors = $derived(problems.filter((p) => (p.severity ?? 'error') === 'error'));
	const warnings = $derived(problems.length - errors.length);
	const checked = $derived(open != null && open.entry.language !== 'text');

	function list(compose: ComposeInfo | undefined, config: ConfigInfo | undefined): Entry[] {
		const result: Entry[] = [];
		if (compose?.supported && compose.file)
			result.push({
				id: COMPOSE,
				label: 'Compose file',
				path: compose.file,
				size: null,
				language: 'yaml'
			});
		for (const f of config?.files ?? [])
			result.push({ ...f, id: f.path, language: languageOf(f.path) });
		return result;
	}

	async function loadList() {
		// The Settings tab may have read both already: show that list at once, then the fresh one.
		const [compose, config] = [peekCompose(server.id), peekConfig(server.id)];
		if (compose && config) entries = list(compose, config);
		const [freshCompose, freshConfig] = await Promise.allSettled([
			loadCompose(server.id),
			loadConfig(server.id)
		]);
		if (freshConfig.status === 'rejected')
			loadError = apiError(freshConfig.reason, 'Could not list the files of this server.');
		entries = list(
			freshCompose.status === 'fulfilled' ? freshCompose.value : undefined,
			freshConfig.status === 'fulfilled' ? freshConfig.value : undefined
		);
	}

	async function show(id: string | null) {
		const entry = entries?.find((e) => e.id === id) ?? null;
		// A refreshed list re-runs this: the open (maybe edited) file stays, one being read is not read twice.
		if (entry && open?.entry.id === entry.id) {
			open.entry = entry;
			reading = null;
			return;
		}
		if (entry && reading === entry.id) return;
		reading = entry?.id ?? null;
		error = null;
		saved = null;
		problems = [];
		if (!entry) {
			open = null;
			return;
		}
		try {
			const content =
				entry.id === COMPOSE
					? (await api.serverId.getComposeFile(server.id)).data.content
					: (await api.serverId.getConfigFile(server.id, { path: entry.id })).data.content;
			if (reading !== entry.id) return;
			open = { entry, content, original: content };
			caret = { line: 1, column: 1 };
		} catch (err) {
			if (reading !== entry.id) return;
			open = null;
			error = apiError(err, `Could not read ${entry.label}.`);
		}
		reading = null;
	}

	// The backend parses the text as the save would and names line and column.
	let checkRun = 0;

	async function runCheck(entry: Entry, content: string) {
		const run = ++checkRun;
		try {
			const result =
				entry.id === COMPOSE
					? (await api.serverId.checkComposeFile(server.id, { content })).data
					: (await api.serverId.checkConfigFile(server.id, { path: entry.id, content })).data;
			if (run === checkRun && open?.entry.id === entry.id) problems = result.problems ?? [];
		} catch {
			// Only a hint: the marks stay as they were and the save checks again.
		}
	}

	$effect(() => {
		if (!open || open.entry.language === 'text') return;
		const { entry, content } = open;
		const timer = setTimeout(() => runCheck(entry, content), CHECK_DELAY_MS);
		return () => clearTimeout(timer);
	});

	function pick(entry: Entry) {
		const path = resolve('/server/[id]/files', { id: server.id });
		// eslint-disable-next-line svelte/no-navigation-without-resolve -- resolved above, plus the query
		goto(`${path}?file=${encodeURIComponent(entry.id)}`, { reset: false });
	}

	async function save() {
		if (!open || !dirty || saving || errors.length) return;
		// Typing goes on during the save (Ctrl+S): only what was sent counts as saved.
		const { entry, content } = open;
		saving = true;
		error = null;
		saved = null;
		try {
			if (entry.id === COMPOSE) {
				const result = (await api.serverId.updateComposeFile(server.id, { content })).data;
				if (open?.entry.id !== entry.id) return;
				if (open.content === content) open.content = result.content;
				open.original = result.content;
				saved =
					'Saved. The old file is kept as .gamefleet-bak; the change applies when the container is recreated.';
			} else {
				const result = (await api.serverId.updateConfigFile(server.id, { path: entry.id, content }))
					.data;
				if (open?.entry.id !== entry.id) return;
				open.entry.size = result.size;
				open.original = content;
				saved = 'Saved. The server reads it on its next start.';
			}
		} catch (err) {
			error = apiError(err, 'Could not save the file.');
		} finally {
			saving = false;
		}
	}

	function discard() {
		if (!open) return;
		open.content = open.original;
		error = null;
	}

	/** Jump to the next problem after the caret, wrapping around. */
	function nextProblem() {
		if (!problems.length) return;
		const sorted = problems.toSorted(
			(a, b) => a.line - b.line || (a.column ?? 1) - (b.column ?? 1)
		);
		const next = sorted.find((p) => p.line > caret.line) ?? sorted[0];
		editor?.reveal(next.line, next.column ?? 1);
	}

	// Same wording as the Settings tab: `compose up -d` also starts a stopped server.
	async function recreate() {
		const running = ctx.running;
		const go = await confirmDialog({
			title: running ? 'Recreate server' : 'Apply and start',
			message: running
				? `Recreate "${server.name}" from its compose file? It stops, saves and starts again.`
				: `Create the container of "${server.name}" from its compose file and start it?`,
			note: running ? 'Players are disconnected.' : undefined,
			confirmLabel: running ? 'Recreate' : 'Start',
			tone: running ? 'danger' : 'primary'
		});
		if (!go || recreating) return;
		recreating = true;
		try {
			if (await ctx.recreate())
				saved = running ? 'Recreated from the compose file.' : 'Created and started.';
		} catch (err) {
			error = apiError(err, 'Could not recreate the container.');
		} finally {
			recreating = false;
		}
	}

	function onKey(event: KeyboardEvent) {
		if ((event.ctrlKey || event.metaKey) && event.key === 's') {
			event.preventDefault();
			save();
		}
	}

	beforeNavigate(async (navigation) => {
		if (!dirty || navigation.type === 'leave') return;
		navigation.cancel();
		const discardChanges = await confirmDialog({
			title: 'Unsaved changes',
			message: `Discard your changes to ${open?.entry.label}?`,
			confirmLabel: 'Discard',
			tone: 'danger'
		});
		if (discardChanges && navigation.to) {
			if (open) open.content = open.original;
			// eslint-disable-next-line svelte/no-navigation-without-resolve -- a URL SvelteKit already resolved
			goto(navigation.to.url);
		}
	});

	const serverId = $derived(server.id);
	$effect(() => {
		if (serverId) untrack(() => loadList());
	});
	// Only a new list or another chosen file opens a file. Typing in the open one must not.
	$effect(() => {
		const id = entries ? (selected ?? entries[0]?.id ?? null) : undefined;
		if (id !== undefined) untrack(() => show(id));
	});
</script>

<svelte:head><title>Files · {server.name} · GameFleet</title></svelte:head>
<svelte:window onkeydown={onKey} onbeforeunload={(e) => dirty && e.preventDefault()} />

<div class="grid gap-5 lg:grid-cols-[15rem_1fr]">
	<nav class="card h-fit p-2 lg:sticky lg:top-4" aria-label="Files">
		{#if !entries}
			<div class="space-y-3 p-2.5" aria-hidden="true">
				<Skeleton class="block h-4 w-32" /><Skeleton class="block h-4 w-28" /><Skeleton
					class="block h-4 w-24"
				/>
			</div>
		{:else if entries.length === 0}
			<p class="hint p-2">{loadError ?? 'GameFleet knows no editable files for this game.'}</p>
		{:else}
			<ul class="space-y-0.5">
				{#each entries as entry (entry.id)}
					{@const active = open?.entry.id === entry.id || (!open && selected === entry.id)}
					<li>
						<button
							class="flex w-full cursor-pointer items-center gap-2 rounded-[var(--radius-control)] px-2.5 py-1.5 text-left text-sm transition-colors {active
								? 'bg-accent-soft text-accent'
								: 'text-ink-2 hover:bg-surface-2 hover:text-ink'}"
							aria-current={active ? 'true' : undefined}
							onclick={() => pick(entry)}
						>
							<Icon name={entry.id === COMPOSE ? 'box' : 'file-text'} size={14} class="shrink-0" />
							<span class="min-w-0 flex-1 truncate">{entry.label}</span>
							{#if active && dirty}
								<span class="h-1.5 w-1.5 shrink-0 rounded-full bg-accent" title="Unsaved changes"
								></span>
							{:else if entry.size != null}
								<span class="text-[11px] text-ink-3">{formatBytes(entry.size)}</span>
							{/if}
						</button>
					</li>
				{/each}
			</ul>
		{/if}
	</nav>

	<section class="card flex min-w-0 flex-col p-4">
		{#if error}
			<p class="notice tone-bad mb-3">
				<Icon name="alert" size={16} class="mt-0.5 shrink-0" />{error}
			</p>
		{/if}
		{#if (loading && !open) || (!entries && !loadError)}
			<div class="mb-3 space-y-2" aria-hidden="true">
				<Skeleton class="block h-4 w-40" /><Skeleton class="block h-3 w-64 max-w-full" />
			</div>
			<Skeleton class="block h-[calc(100vh-19rem)] min-h-[24rem] w-full" />
		{:else if open}
			<div class="mb-3 flex flex-wrap items-center justify-between gap-3">
				<div class="min-w-0">
					<h2 class="section-title">
						{open.entry.label}{#if dirty}<span
								class="h-1.5 w-1.5 rounded-full bg-accent"
								title="Unsaved changes"
							></span>{/if}
					</h2>
					<p class="hint truncate font-mono">{open.entry.path}</p>
				</div>
				<div class="flex items-center gap-2">
					{#if dirty}
						<button class="btn-ghost btn-sm" onclick={discard} disabled={saving}>Discard</button>
					{/if}
					<button
						class="btn-primary btn-sm"
						onclick={save}
						disabled={!dirty || saving || errors.length > 0}
						title={errors.length ? 'Fix the marked error first' : 'Ctrl+S'}
					>
						<Icon name="save" size={14} />{saving ? 'Saving…' : 'Save'}
					</button>
				</div>
			</div>
			{#if saved}
				<div class="notice tone-ok mb-3 items-center">
					<Icon name="check" size={16} class="shrink-0" /><span class="flex-1">{saved}</span>
					{#if open.entry.id === COMPOSE}
						<button class="btn-outline btn-sm" onclick={recreate} disabled={recreating}>
							<Icon
								name="rotate-cw"
								size={14}
								class={recreating ? 'animate-spin' : ''}
							/>{recreating ? 'Recreating…' : ctx.running ? 'Recreate now' : 'Apply and start'}
						</button>
					{/if}
				</div>
			{/if}
			{#if open.entry.label === 'server.properties'}
				<p class="hint mb-2">
					Keys set in the compose file are rewritten by the image on every start; change those under
					<a
						class="text-accent hover:underline"
						href={resolve('/server/[id]/settings', { id: server.id })}
					>
						Settings
					</a>.
				</p>
			{/if}

			<div class="h-[calc(100vh-19rem)] min-h-[24rem]">
				<CodeEditor
					bind:this={editor}
					bind:value={open.content}
					bind:caret
					language={open.entry.language}
					{problems}
					label={open.entry.label}
				/>
			</div>

			<div
				class="mt-2 flex flex-wrap items-center justify-between gap-x-4 gap-y-1 text-xs text-ink-3"
			>
				<div class="flex items-center gap-3">
					{#if !checked}
						<span>No check for this file type</span>
					{:else if problems.length === 0}
						<span class="inline-flex items-center gap-1.5">
							<Icon name="check" size={13} />No problems found
						</span>
					{:else}
						<button
							class="inline-flex cursor-pointer items-center gap-1.5 font-medium hover:underline {errors.length
								? 'text-bad'
								: 'text-warn'}"
							onclick={nextProblem}
							title="Go to the next problem"
						>
							<Icon name="alert" size={13} />
							{[
								errors.length && `${errors.length} error${errors.length === 1 ? '' : 's'}`,
								warnings && `${warnings} warning${warnings === 1 ? '' : 's'}`
							]
								.filter(Boolean)
								.join(', ')}
						</button>
					{/if}
				</div>
				<div class="flex items-center gap-3 font-mono">
					<span class="hidden font-sans xl:inline">
						Tab indents{LINE_COMMENT[open.entry.language] ? ' · Ctrl+/ comments' : ''} · Ctrl+S saves
					</span>
					<span>Ln {caret.line}, Col {caret.column}</span>
					<span>{LANGUAGE_LABEL[open.entry.language]}</span>
				</div>
			</div>

			{#if problems.length}
				<ul class="mt-2 space-y-1">
					{#each problems.slice(0, LISTED_PROBLEMS) as problem, i (i)}
						<li>
							<button
								class="flex w-full cursor-pointer items-start gap-2 rounded-[var(--radius-control)] px-2 py-1 text-left text-xs hover:bg-surface-2"
								onclick={() => editor?.reveal(problem.line, problem.column ?? 1)}
							>
								<span
									class="mt-1 h-1.5 w-1.5 shrink-0 rounded-full {(problem.severity ?? 'error') ===
									'error'
										? 'bg-bad'
										: 'bg-warn'}"
								></span>
								<span class="shrink-0 font-mono text-ink-3">Ln {problem.line}</span>
								<span class="text-ink-2">{problem.message}</span>
							</button>
						</li>
					{/each}
					{#if problems.length > LISTED_PROBLEMS}
						<li class="hint px-2">and {problems.length - LISTED_PROBLEMS} more</li>
					{/if}
				</ul>
			{/if}
		{:else if entries?.length}
			<p class="hint">Pick a file.</p>
		{/if}
	</section>
</div>
