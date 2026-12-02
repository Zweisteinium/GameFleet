// Applies the theme before first paint, so dark mode does not flash light. A file, not an inline script:
// the CSP forbids those. The block keeps the names out of the global scope.
{
	// ?theme=light|dark overrides the saved choice, for shared links and screenshots.
	let theme = new URLSearchParams(location.search).get('theme');
	if (theme !== 'light' && theme !== 'dark') {
		try {
			theme = localStorage.getItem('theme');
		} catch {
			theme = null; // Storage can be unavailable (private mode).
		}
	}
	const dark = theme ? theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
	document.documentElement.dataset.theme = dark ? 'dark' : 'light';
}
