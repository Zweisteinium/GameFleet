/**
 * Minimal syntax highlighting for the raw file editor: YAML (compose files), JSON (player lists), Java
 * properties (server.properties) and INI (Unreal engine configs). A small tokenizer per line, no library;
 * the colours only help reading, the backend's check decides what is broken.
 */

export type Language = 'yaml' | 'json' | 'properties' | 'ini' | 'text';

export const LANGUAGE_LABEL: Record<Language, string> = {
	yaml: 'YAML',
	json: 'JSON',
	properties: 'Properties',
	ini: 'INI',
	text: 'Text'
};

/** What starts a line comment (Ctrl+/ toggles it); JSON has none. */
export const LINE_COMMENT: Record<Language, string | null> = {
	yaml: '#',
	json: null,
	properties: '#',
	ini: ';',
	text: null
};

/** Above this many characters the editor shows plain text: highlighting every keystroke would lag. */
export const HIGHLIGHT_LIMIT = 200_000;

export function languageOf(path: string): Language {
	const name = path.toLowerCase().split('/').pop() ?? '';
	if (name.endsWith('.yml') || name.endsWith('.yaml')) return 'yaml';
	if (name.endsWith('.json')) return 'json';
	if (name.endsWith('.properties')) return 'properties';
	if (name.endsWith('.ini')) return 'ini';
	return 'text';
}

type Kind = 'key' | 'str' | 'num' | 'lit' | 'com' | 'punct' | 'sec' | 'var' | 'tag';
interface Token {
	text: string;
	kind?: Kind;
}

const NUMBER = /^[-+]?(\d[\d_]*(\.\d+)?([eE][-+]?\d+)?|\.\d+|0x[0-9a-fA-F]+)$/;
const YAML_LITERAL = /^(true|false|yes|no|on|off|null|~)$/i;
const INTERPOLATION = /\$\{[^}]*\}?|\$[A-Za-z_][A-Za-z0-9_]*/g;

/** Plain or quoted text with compose's ${VAR} references picked out. */
function withVars(text: string, kind?: Kind): Token[] {
	const out: Token[] = [];
	let last = 0;
	for (const match of text.matchAll(INTERPOLATION)) {
		if (match.index > last) out.push({ text: text.slice(last, match.index), kind });
		out.push({ text: match[0], kind: 'var' });
		last = match.index + match[0].length;
	}
	if (last < text.length) out.push({ text: text.slice(last), kind });
	return out;
}

function scalar(text: string, literal: RegExp): Kind | undefined {
	const value = text.trim();
	if (NUMBER.test(value)) return 'num';
	if (literal.test(value)) return 'lit';
	return undefined;
}

// ---- YAML ----------------------------------------------------------------------------------------------

interface YamlState {
	/** Inside a `|` or `>` block: lines indented deeper than this are text. */
	block: number | null;
}

const YAML_KEY =
	/^((?:"(?:\\.|[^"\\])*"|'(?:''|[^'])*'|[^\s#'"\-[\]{},][^#]*?|-[^\s#][^#]*?))(\s*:)(?=\s|$)/;

function yamlValue(rest: string, indent: number, state: YamlState): Token[] {
	const out: Token[] = [];
	let i = 0;
	while (i < rest.length) {
		const ch = rest[i];
		if (ch === ' ' || ch === '\t') {
			let j = i;
			while (j < rest.length && (rest[j] === ' ' || rest[j] === '\t')) j++;
			out.push({ text: rest.slice(i, j) });
			i = j;
		} else if (ch === '#' && (i === 0 || /\s/.test(rest[i - 1]))) {
			out.push({ text: rest.slice(i), kind: 'com' });
			break;
		} else if (ch === '"' || ch === "'") {
			let j = i + 1;
			while (j < rest.length) {
				if (ch === '"' && rest[j] === '\\') j += 2;
				else if (ch === "'" && rest[j] === "'" && rest[j + 1] === "'") j += 2;
				else if (rest[j] === ch) {
					j++;
					break;
				} else j++;
			}
			out.push(...withVars(rest.slice(i, j), 'str'));
			i = j;
		} else if ((ch === '|' || ch === '>') && /^[|>][-+0-9]*\s*(#.*)?$/.test(rest.slice(i))) {
			const indicator = rest.slice(i).match(/^[|>][-+0-9]*/)![0];
			out.push({ text: indicator, kind: 'punct' });
			state.block = indent;
			i += indicator.length;
		} else if ('[]{},'.includes(ch)) {
			out.push({ text: ch, kind: 'punct' });
			i++;
		} else if (
			(ch === '&' || ch === '*' || ch === '!') &&
			i + 1 < rest.length &&
			!/\s/.test(rest[i + 1])
		) {
			let j = i + 1;
			while (j < rest.length && !/[\s,[\]{}]/.test(rest[j])) j++;
			out.push({ text: rest.slice(i, j), kind: 'tag' });
			i = j;
		} else {
			// A plain scalar runs to a comment, or inside [ ] / { } to the next separator; a compose
			// ${VAR} inside it is part of the text, braces included.
			let j = i;
			while (
				j < rest.length &&
				!(rest[j] === '#' && /\s/.test(rest[j - 1] ?? ' ')) &&
				!',[]{}'.includes(rest[j])
			) {
				if (rest[j] === '$' && rest[j + 1] === '{') {
					const close = rest.indexOf('}', j);
					j = close === -1 ? rest.length : close + 1;
				} else j++;
			}
			let text = rest.slice(i, j);
			const trailing = text.length - text.trimEnd().length;
			text = text.trimEnd();
			out.push(...withVars(text, scalar(text, YAML_LITERAL)));
			if (trailing) out.push({ text: ' '.repeat(trailing) });
			i = j;
		}
	}
	return out;
}

function yamlLine(line: string, state: YamlState): Token[] {
	const indent = line.length - line.trimStart().length;
	if (state.block !== null) {
		if (!line.trim() || indent > state.block) return [{ text: line, kind: 'str' }];
		state.block = null;
	}
	const out: Token[] = [{ text: line.slice(0, indent) }];
	let rest = line.slice(indent);
	if (!rest) return out;
	if (rest.startsWith('#')) return [...out, { text: rest, kind: 'com' }];
	if (/^(---|\.\.\.)(\s|$)/.test(rest)) return [...out, { text: rest, kind: 'punct' }];
	let depth = indent;
	// List items: "- " may be followed by a key, an environment entry or a value.
	while (/^-(\s|$)/.test(rest)) {
		const dash = rest.match(/^-\s*/)![0];
		out.push({ text: '-', kind: 'punct' }, { text: dash.slice(1) });
		depth += dash.length;
		rest = rest.slice(dash.length);
		const env = rest.match(/^([A-Za-z_][A-Za-z0-9_.]*)(=)(.*)$/);
		if (env && !rest.includes(': ')) {
			out.push({ text: env[1], kind: 'key' }, { text: '=', kind: 'punct' });
			out.push(...yamlValue(env[3], depth, state));
			return out;
		}
	}
	const key = rest.match(YAML_KEY);
	if (key) {
		out.push({ text: key[1], kind: 'key' }, { text: key[2], kind: 'punct' });
		rest = rest.slice(key[0].length);
	}
	out.push(...yamlValue(rest, indent, state));
	return out;
}

// ---- JSON ----------------------------------------------------------------------------------------------

const JSON_TOKEN =
	/"(?:\\.|[^"\\])*"?|-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?|true|false|null|[{}[\],:]|\s+|[^\s"{}[\],:]+/g;

function jsonLine(line: string): Token[] {
	const out: Token[] = [];
	const parts = line.match(JSON_TOKEN) ?? [];
	parts.forEach((part, index) => {
		let kind: Kind | undefined;
		if (part.startsWith('"')) {
			const next = parts.slice(index + 1).find((p) => p.trim());
			kind = next === ':' ? 'key' : 'str';
		} else if (/^-?\d/.test(part)) kind = 'num';
		else if (part === 'true' || part === 'false' || part === 'null') kind = 'lit';
		else if (/^[{}[\],:]$/.test(part)) kind = 'punct';
		out.push({ text: part, kind });
	});
	return out;
}

// ---- properties and ini -----------------------------------------------------------------------------------

const BOOLEAN = /^(true|false)$/i;

function value(text: string): Token[] {
	const lead = text.length - text.trimStart().length;
	const body = text.slice(lead);
	const quoted = /^".*"$/.test(body.trim());
	return [
		{ text: text.slice(0, lead) },
		{ text: body, kind: quoted ? 'str' : scalar(body, BOOLEAN) }
	];
}

interface PropertiesState {
	continued: boolean;
}

function continues(line: string): boolean {
	return (line.length - line.replace(/\\+$/, '').length) % 2 === 1;
}

function propertiesLine(line: string, state: PropertiesState): Token[] {
	if (state.continued) {
		state.continued = continues(line);
		return [{ text: line }];
	}
	if (/^\s*[#!]/.test(line)) return [{ text: line, kind: 'com' }];
	state.continued = continues(line);
	const match = line.match(/^(\s*)((?:\\.|[^=:\s\\])+)(\s*[=:]\s*|\s+)?(.*)$/);
	if (!match) return [{ text: line }];
	return [
		{ text: match[1] },
		{ text: match[2], kind: 'key' },
		{ text: match[3] ?? '', kind: 'punct' },
		...value(match[4])
	];
}

function iniLine(line: string): Token[] {
	if (/^\s*[;#]/.test(line)) return [{ text: line, kind: 'com' }];
	if (/^\s*\[/.test(line)) return [{ text: line, kind: 'sec' }];
	const match = line.match(/^(\s*)([^=]+?)(\s*=)(.*)$/);
	if (!match) return [{ text: line }];
	return [
		{ text: match[1] },
		{ text: match[2], kind: 'key' },
		{ text: match[3], kind: 'punct' },
		...value(match[4])
	];
}

// ---- rendering -----------------------------------------------------------------------------------------

export function tokenize(language: Language, text: string): Token[][] {
	const lines = text.split('\n');
	if (language === 'text' || text.length > HIGHLIGHT_LIMIT)
		return lines.map((line) => [{ text: line }]);
	const yaml: YamlState = { block: null };
	const properties: PropertiesState = { continued: false };
	return lines.map((line) => {
		if (language === 'yaml') return yamlLine(line, yaml);
		if (language === 'json') return jsonLine(line);
		if (language === 'properties') return propertiesLine(line, properties);
		return iniLine(line);
	});
}

function escape(text: string): string {
	return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function span(text: string, kind?: Kind, extra = ''): string {
	if (!text) return '';
	const classes = [kind ? `tk-${kind}` : '', extra].filter(Boolean).join(' ');
	return classes ? `<span class="${classes}">${escape(text)}</span>` : escape(text);
}

/**
 * HTML for the highlight layer. `marks` maps a 1-based line to the 1-based column of a problem, which gets a
 * wavy underline (a column past the end marks a space there).
 */
export function highlight(
	language: Language,
	text: string,
	marks: Map<number, { column: number; severity: string }> = new Map()
): string {
	return tokenize(language, text)
		.map((tokens, index) => {
			const mark = marks.get(index + 1);
			if (!mark) return tokens.map((t) => span(t.text, t.kind)).join('');
			const at = Math.max(0, mark.column - 1);
			const cls = `tk-mark tk-mark-${mark.severity}`;
			let offset = 0;
			let html = '';
			let placed = false;
			for (const t of tokens) {
				const end = offset + t.text.length;
				if (!placed && at >= offset && at < end) {
					const local = at - offset;
					html += span(t.text.slice(0, local), t.kind);
					html += span(t.text[local], t.kind, cls);
					html += span(t.text.slice(local + 1), t.kind);
					placed = true;
				} else html += span(t.text, t.kind);
				offset = end;
			}
			return placed ? html : html + span(' ', undefined, cls);
		})
		.join('\n');
}
