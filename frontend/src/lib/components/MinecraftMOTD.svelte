<script lang="ts">
	import parse from '@sfirew/minecraft-motd-parser';

	interface Props {
		motd: string;
		class?: string;
	}

	let { motd, class: className = '' }: Props = $props();

	function toHtml(text: string): string {
		try {
			return parse.textToHTML(text);
		} catch (error) {
			// textToHTML needs Object.hasOwn (Safari 15.4+). Older browsers get the text without codes.
			console.warn('Failed to parse Minecraft MOTD:', error);
			return parse.htmlStringFormatting(text.replace(/§[0-9a-fk-or]/gi, ''));
		}
	}
</script>

<div class={['minecraft-motd', className]}>
	<!-- eslint-disable-next-line svelte/no-at-html-tags -- the parser escapes the server's text -->
	{@html toHtml(motd)}
</div>
