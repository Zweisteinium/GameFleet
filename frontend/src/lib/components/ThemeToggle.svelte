<script lang="ts">
	import { onMount } from 'svelte';
	import { on } from 'svelte/events';
	import Icon from './Icon.svelte';

	let isDark = $state(false);

	function saved(): string | null {
		try {
			return localStorage.getItem('theme');
		} catch {
			return null; // Storage can be unavailable (private mode).
		}
	}

	function apply(dark: boolean) {
		isDark = dark;
		document.documentElement.dataset.theme = dark ? 'dark' : 'light';
	}

	function toggle() {
		apply(!isDark);
		try {
			localStorage.setItem('theme', isDark ? 'dark' : 'light');
		} catch {
			// Storage can be unavailable (private mode, quota). The value is only a convenience.
		}
	}

	onMount(() => {
		isDark = document.documentElement.dataset.theme === 'dark';
		// Without a saved choice the theme follows the system's.
		return on(matchMedia('(prefers-color-scheme: dark)'), 'change', (e) => {
			if (!saved()) apply(e.matches);
		});
	});
</script>

<button
	class="btn-ghost btn-icon"
	onclick={toggle}
	aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
	title={isDark ? 'Light mode' : 'Dark mode'}
>
	<Icon name={isDark ? 'sun' : 'moon'} size={18} />
</button>
