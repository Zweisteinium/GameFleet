<script lang="ts">
	import type { FileProblem } from '#lib/api/Api.ts';
	import { HIGHLIGHT_LIMIT, LINE_COMMENT, highlight, type Language } from '#lib/highlight.ts';

	interface Props {
		value: string;
		language: Language;
		/** Marked in the text (wavy underline), in the gutter and as a tinted line. */
		problems?: FileProblem[];
		label: string;
		/** Moves when the caret does; the page shows it in its status line. */
		caret?: { line: number; column: number };
	}

	let {
		value = $bindable(''),
		language,
		problems = [],
		label,
		caret = $bindable({ line: 1, column: 1 })
	}: Props = $props();

	/** Must match .code-layer in app.css. */
	const LINE = 20;
	const PAD = 8;
	const INDENT = '  ';

	let area = $state<HTMLTextAreaElement>();
	let layer = $state<HTMLDivElement>();
	let scrollTop = $state(0);
	let focused = $state(false);
	// Esc, then Tab, leaves the editor; otherwise Tab indents.
	let tabLeaves = false;

	const lines = $derived(value.split('\n').length);
	const byLine = $derived.by(() => {
		// Built fresh on every change and never mutated afterwards, so it needs no reactivity of its own.
		// eslint-disable-next-line svelte/prefer-svelte-reactivity
		const map = new Map<number, { column: number; severity: string }>();
		for (const p of problems) {
			const severity = p.severity ?? 'error';
			const known = map.get(p.line);
			if (!known || (known.severity === 'warning' && severity === 'error'))
				map.set(p.line, { column: p.column ?? 1, severity });
		}
		return map;
	});
	// Trailing newline plus a space: a final empty line still gets its height in the layer.
	const html = $derived(highlight(language, value, byLine) + '\n ');
	const gutterWidth = $derived(`${Math.max(2, String(lines).length) + 2}ch`);

	function sync() {
		if (!area || !layer) return;
		layer.scrollTop = area.scrollTop;
		layer.scrollLeft = area.scrollLeft;
		scrollTop = area.scrollTop;
	}

	function track() {
		if (!area) return;
		const before = area.value.slice(0, area.selectionStart);
		const line = before.split('\n').length;
		caret = { line, column: area.selectionStart - before.lastIndexOf('\n') };
	}

	/** Replace a range through the browser's editing command, so Ctrl+Z still undoes it. */
	function replace(start: number, end: number, text: string, select?: [number, number]) {
		if (!area) return;
		area.setSelectionRange(start, end);
		if (!document.execCommand('insertText', false, text)) {
			area.setRangeText(text, start, end, 'end');
			area.dispatchEvent(new Event('input', { bubbles: true }));
		}
		if (select) area.setSelectionRange(...select);
		track();
	}

	/** Start of the first and end of the last line the selection touches. */
	function selectedLines(): [number, number] {
		const text = area!.value;
		const { selectionStart: s, selectionEnd: e } = area!;
		const from = text.lastIndexOf('\n', s - 1) + 1;
		// A selection that ends right after a newline does not include the next line.
		const stop = e > s && text[e - 1] === '\n' ? e - 1 : e;
		const next = text.indexOf('\n', stop);
		return [from, next === -1 ? text.length : next];
	}

	function editLines(change: (line: string) => string) {
		const [from, to] = selectedLines();
		const block = area!.value.slice(from, to);
		const changed = block.split('\n').map(change).join('\n');
		if (changed === block) return;
		const single = !block.includes('\n');
		const shift = changed.length - block.length;
		const caretAt = area!.selectionStart;
		replace(
			from,
			to,
			changed,
			single
				? [Math.max(from, caretAt + shift), Math.max(from, caretAt + shift)]
				: [from, from + changed.length]
		);
	}

	function outdent(line: string): string {
		if (line.startsWith('\t')) return line.slice(1);
		return line.replace(/^ {1,2}/, '');
	}

	function toggleComment() {
		const mark = LINE_COMMENT[language];
		if (!mark || !area) return;
		const [from, to] = selectedLines();
		const block = area.value.slice(from, to).split('\n');
		const filled = block.filter((l) => l.trim());
		const commented = filled.length > 0 && filled.every((l) => l.trimStart().startsWith(mark));
		editLines((l) => {
			if (!l.trim()) return l;
			if (commented) return l.replace(new RegExp(`^(\\s*)\\${mark} ?`), '$1');
			const lead = l.length - l.trimStart().length;
			return `${l.slice(0, lead)}${mark} ${l.slice(lead)}`;
		});
	}

	function onkeydown(event: KeyboardEvent) {
		if (!area) return;
		const mod = event.ctrlKey || event.metaKey;
		if (event.key === 'Escape') {
			tabLeaves = true;
			return;
		}
		if (event.key === 'Tab' && !mod && !event.altKey) {
			if (tabLeaves) return;
			event.preventDefault();
			const { selectionStart: s, selectionEnd: e } = area;
			if (event.shiftKey) editLines(outdent);
			else if (s !== e && area.value.slice(s, e).includes('\n'))
				editLines((l) => (l ? INDENT + l : l));
			else replace(s, e, INDENT);
		} else if (event.key === 'Enter' && !mod && !event.shiftKey && !event.altKey) {
			// Keep the indentation; one step deeper after a YAML key without value or an opening bracket.
			const { selectionStart: s, selectionEnd: e } = area;
			const start = area.value.lastIndexOf('\n', s - 1) + 1;
			const before = area.value.slice(start, s);
			let indent = before.match(/^[ \t]*/)![0];
			const trimmed = before.trimEnd();
			if (
				(language === 'yaml' && /:$/.test(trimmed) && !trimmed.trimStart().startsWith('#')) ||
				(language === 'json' && /[[{]$/.test(trimmed))
			)
				indent += INDENT;
			event.preventDefault();
			replace(s, e, '\n' + indent);
		} else if (mod && event.key === '/') {
			event.preventDefault();
			toggleComment();
		}
		tabLeaves = false;
	}

	/** Put the caret on a line and column and scroll it to the middle. */
	export function reveal(line: number, column = 1) {
		if (!area) return;
		const rows = area.value.split('\n');
		let offset = 0;
		for (let i = 0; i < Math.min(line - 1, rows.length - 1); i++) offset += rows[i].length + 1;
		const at =
			offset +
			Math.min(Math.max(0, column - 1), rows[Math.min(line, rows.length) - 1]?.length ?? 0);
		area.focus();
		area.setSelectionRange(at, at);
		area.scrollTop = Math.max(0, (line - 1) * LINE - area.clientHeight / 2);
		sync();
		track();
	}

	const top = (line: number) => PAD + (line - 1) * LINE - scrollTop;
</script>

<div
	class="code-editor relative h-full overflow-hidden rounded-[var(--radius-control)] border border-line-2 bg-surface-1 transition-colors {focused
		? 'border-accent'
		: ''}"
	style="--gutter: {gutterWidth}"
>
	<!-- Line tints sit behind both the gutter and the text. -->
	<div class="pointer-events-none absolute inset-0" aria-hidden="true">
		{#if focused}
			<div
				class="absolute right-0 left-0 bg-ink/[0.035]"
				style="top: {top(caret.line)}px; height: {LINE}px"
			></div>
		{/if}
		{#each [...byLine] as [line, mark] (line)}
			<div
				class="absolute right-0 left-0 {mark.severity === 'error' ? 'bg-bad/10' : 'bg-warn/10'}"
				style="top: {top(line)}px; height: {LINE}px"
			></div>
		{/each}
	</div>

	<div
		class="code-gutter pointer-events-none absolute top-0 bottom-0 left-0 overflow-hidden border-r border-line text-right text-ink-3 select-none"
		aria-hidden="true"
	>
		<div class="code-layer" style="padding: {PAD}px 8px; transform: translateY({-scrollTop}px)">
			{#each { length: lines }, i}
				<div
					class={byLine.get(i + 1)?.severity === 'error'
						? 'font-semibold text-bad'
						: byLine.get(i + 1)
							? 'font-semibold text-warn'
							: focused && caret.line === i + 1
								? 'text-ink-2'
								: ''}
				>
					{i + 1}
				</div>
			{/each}
		</div>
	</div>

	<!-- A div, not a pre: Svelte trims the whitespace around the content, and .code-layer keeps the text's own. -->
	<div
		bind:this={layer}
		class="code-layer code-pane pointer-events-none absolute top-0 right-0 bottom-0 overflow-hidden text-ink"
		aria-hidden="true"
	>
		<!-- eslint-disable-next-line svelte/no-at-html-tags -- highlight() escapes every character of the text -->
		{@html html}
	</div>
	<textarea
		bind:this={area}
		bind:value
		class="code-layer code-pane code-input absolute top-0 right-0 bottom-0 resize-none overflow-auto bg-transparent outline-none"
		aria-label={label}
		spellcheck="false"
		autocapitalize="off"
		autocomplete="off"
		wrap="off"
		onscroll={sync}
		oninput={track}
		onkeyup={track}
		onclick={track}
		onselect={track}
		{onkeydown}
		onfocus={() => {
			focused = true;
			track();
		}}
		onblur={() => (focused = false)}></textarea>
	{#if value.length > HIGHLIGHT_LIMIT}
		<span class="hint absolute top-2 right-4 rounded bg-surface-1 px-1.5">
			Large file: no colours
		</span>
	{/if}
</div>

<style>
	.code-gutter {
		width: var(--gutter);
	}
	.code-pane {
		left: var(--gutter);
	}
	/* Room past the end, so the layer can scroll as far as the textarea with its scrollbars. */
	div.code-pane {
		padding-right: 48px;
		padding-bottom: 48px;
	}
	.code-input {
		color: transparent;
		-webkit-text-fill-color: transparent;
		caret-color: var(--ink);
	}
	.code-input::selection {
		background: color-mix(in oklab, var(--accent) 28%, transparent);
	}
</style>
