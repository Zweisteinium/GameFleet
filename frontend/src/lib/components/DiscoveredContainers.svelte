<script lang="ts">
	import { apiError } from '#lib/errors.ts';
	import { GameServerType, type DiscoveredContainer } from '#lib/api/Api.ts';
	import { api } from '#lib/api/ApiService.ts';
	import { GAME_LABELS, gameLabel } from '#lib/games.ts';
	import Icon from './Icon.svelte';

	interface Props {
		items: DiscoveredContainer[];
		/** Called after an import so the dashboard can reload its server list. */
		onChanged: () => Promise<void> | void;
	}

	let { items, onChanged }: Props = $props();

	let busy = $state<string | null>(null);
	let error = $state<string | null>(null);
	let choice = $state<Record<string, GameServerType>>({});
	let showHidden = $state(false);

	const candidates = $derived(items.filter((item) => !item.server_id && !item.ignored));
	const hidden = $derived(items.filter((item) => !item.server_id && item.ignored));
	const shown = $derived(showHidden ? [...candidates, ...hidden] : candidates);
	const games = Object.entries(GAME_LABELS).sort((a, b) => a[1].localeCompare(b[1]));

	const CONFIDENCE: Record<string, { label: string; tone: string }> = {
		image: { label: 'known image', tone: 'tone-ok' },
		keyword: { label: 'name match', tone: 'tone-warn' },
		port: { label: 'port match', tone: 'tone-warn' }
	};

	async function act(name: string, fn: () => Promise<unknown>) {
		busy = name;
		error = null;
		try {
			await fn();
			await onChanged();
		} catch (err) {
			error = apiError(err, 'The request failed.');
		} finally {
			busy = null;
		}
	}

	function importContainer(item: DiscoveredContainer) {
		const game = choice[item.container.name] ?? item.detected?.game;
		return act(item.container.name, () =>
			api.import.importContainer({ container_name: item.container.name, game })
		);
	}
</script>

{#if candidates.length > 0 || hidden.length > 0}
	<section class="card p-4 sm:p-5">
		<div class="mb-3 flex flex-wrap items-center justify-between gap-2">
			<h2 class="section-title">
				<Icon name="box" size={16} class="text-ink-3" />
				Containers on this host
				{#if candidates.length}<span class="text-sm font-normal text-ink-3">
						({candidates.length} not imported)
					</span>{/if}
			</h2>
			{#if hidden.length}
				<button class="btn-ghost btn-sm" onclick={() => (showHidden = !showHidden)}>
					<Icon name={showHidden ? 'eye-off' : 'eye'} size={14} />
					{showHidden ? 'Hide' : 'Show'}
					{hidden.length} hidden
				</button>
			{/if}
		</div>

		{#if error}
			<p class="notice tone-bad mb-3">
				<Icon name="alert" size={16} class="mt-0.5 shrink-0" />{error}
			</p>
		{/if}

		{#if candidates.length === 0}
			<p class="text-sm text-ink-3">Every detected game server is already in your fleet.</p>
		{/if}

		<ul class="divide-y divide-line">
			{#each shown as item (item.container.name)}
				{@const detected = item.detected}
				{@const guessed = detected?.confidence === 'keyword' || detected?.confidence === 'port'}
				{@const confidence = detected && CONFIDENCE[detected.confidence]}
				<li
					class={['flex flex-wrap items-center gap-x-4 gap-y-2 py-3', item.ignored && 'opacity-60']}
				>
					<span
						class={[
							'pill grid h-9 w-9 shrink-0 place-items-center rounded-[var(--radius-control)] px-0',
							item.container.state === 'running' ? 'tone-ok' : 'tone-neutral'
						]}
						title={item.container.status}
					>
						<Icon name="box" size={16} />
					</span>
					<div class="min-w-0 flex-1 basis-48">
						<p class="truncate font-mono text-sm font-semibold">{item.container.name}</p>
						<p class="truncate text-xs text-ink-3">
							{item.container.image} · {item.container.status}{#if item.container.compose_dir}
								· <span class="font-mono">{item.container.compose_dir}</span>{/if}
						</p>
					</div>
					{#if detected}
						<div class="flex min-w-0 flex-wrap items-center gap-2 text-xs">
							{#if guessed && !item.ignored}
								<div class="relative">
									<select
										class="input h-8 w-48 appearance-none pr-8 text-xs"
										value={choice[item.container.name] ?? detected.game}
										onchange={(e) =>
											(choice[item.container.name] = e.currentTarget.value as GameServerType)}
										aria-label="Game"
									>
										{#each games as [value, label] (value)}
											<option {value}>{label}</option>
										{/each}
									</select>
									<Icon
										name="chevron-down"
										size={14}
										class="pointer-events-none absolute top-1/2 right-2.5 -translate-y-1/2 text-ink-3"
									/>
								</div>
							{:else}
								<span class="font-medium">{gameLabel(detected.game)}</span>
							{/if}
							<span
								class="pill {confidence?.tone ?? 'tone-neutral'}"
								title={detected.reasons.join('; ')}
							>
								{confidence?.label ?? detected.confidence}
							</span>
							<span class="meta font-mono">
								<Icon name="globe" size={12} />{detected.address}:{detected.port}
							</span>
							{#if detected.has_rcon_password}<span
									class="meta"
									title="RCON password found in the container"
								>
									<Icon name="key" size={12} />RCON
								</span>{/if}
						</div>
					{/if}
					<div class="ml-auto flex items-center gap-1.5">
						{#if item.ignored}
							<button
								class="btn-ghost btn-sm"
								disabled={busy !== null}
								onclick={() =>
									act(item.container.name, () =>
										api.ignored.unignoreContainer(item.container.name)
									)}
							>
								<Icon name="eye" size={14} />Show again
							</button>
						{:else}
							<button
								class="btn-ghost btn-sm"
								disabled={busy !== null}
								title="Hide this container from discovery"
								aria-label="Hide {item.container.name} from discovery"
								onclick={() =>
									act(item.container.name, () => api.ignored.ignoreContainer(item.container.name))}
							>
								<Icon name="eye-off" size={14} />
							</button>
							<button
								class="btn-primary btn-sm"
								disabled={busy !== null || !detected}
								onclick={() => importContainer(item)}
							>
								<Icon name="download" size={14} />
								{busy === item.container.name ? 'Importing…' : 'Import'}
							</button>
						{/if}
					</div>
				</li>
			{/each}
		</ul>
	</section>
{/if}
