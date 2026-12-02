<script lang="ts" module>
	import type { ServerStatus } from '#lib/api/Api.ts';

	const BADGES = {
		online: { label: 'Online', tone: 'tone-ok' },
		offline: { label: 'Offline', tone: 'tone-bad' },
		unknown: { label: 'Unknown', tone: 'tone-warn' },
		starting: { label: 'Starting', tone: 'tone-accent' }
	} satisfies Record<ServerStatus, { label: string; tone: string }>;
</script>

<script lang="ts">
	interface Props {
		status: ServerStatus;
		isChecking?: boolean;
		size?: 'sm' | 'md';
	}

	let { status, isChecking = false, size = 'sm' }: Props = $props();

	const badge = $derived(BADGES[status]);
</script>

<span class={['pill', badge.tone, size === 'md' && 'h-7 px-2.5 text-sm']}>
	<span
		class={[
			'h-1.5 w-1.5 rounded-full bg-current',
			(isChecking || status === 'starting') && 'animate-pulse'
		]}
	></span>
	{isChecking ? 'Checking' : badge.label}
</span>
