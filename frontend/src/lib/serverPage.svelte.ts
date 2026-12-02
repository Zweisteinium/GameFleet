import { createContext } from 'svelte';
import type { GameServerPublic, HostStats } from '#lib/api/Api.ts';
import type { LiveServerInfo } from '#lib/api/types.ts';

/** What the server layout shares with its tabs: the server, its live data and the power actions. */
export interface ServerPage {
	readonly server: GameServerPublic;
	readonly liveInfo: LiveServerInfo | null;
	readonly hostStats: HostStats | undefined;
	readonly isLocal: boolean;
	readonly running: boolean;
	readonly refreshing: boolean;
	/** False when the user declined to stop another server that holds the port: nothing happened. */
	power(action: 'start' | 'stop' | 'restart'): Promise<boolean>;
	/** `docker compose up -d` for the server: applies a changed compose file. False as for power(). */
	recreate(): Promise<boolean>;
	refresh(): Promise<void>;
	/** Re-query a few times after the container changed. */
	settle(): void;
}

export const [serverPage, setServerPage] = createContext<ServerPage>();
