/* eslint-disable */
/* tslint:disable */
// @ts-nocheck
/*
 * ---------------------------------------------------------------
 * ## THIS FILE WAS GENERATED VIA SWAGGER-TYPESCRIPT-API        ##
 * ##                                                           ##
 * ## AUTHOR: acacode                                           ##
 * ## SOURCE: https://github.com/acacode/swagger-typescript-api ##
 * ---------------------------------------------------------------
 */

/** ServerStatus */
export enum ServerStatus {
	Online = 'online',
	Offline = 'offline',
	Unknown = 'unknown',
	Starting = 'starting'
}

/** QueryProtocol */
export enum QueryProtocol {
	MinecraftJava = 'minecraft_java',
	MinecraftBedrock = 'minecraft_bedrock',
	A2S = 'a2s',
	FactorioRcon = 'factorio_rcon',
	SatisfactoryApi = 'satisfactory_api',
	ArkEos = 'ark_eos'
}

/** GameServerType */
export enum GameServerType {
	Minecraft = 'minecraft',
	MinecraftBedrock = 'minecraft_bedrock',
	Factorio = 'factorio',
	Satisfactory = 'satisfactory',
	ArkAse = 'ark_ase',
	ArkAsa = 'ark_asa',
	Valheim = 'valheim',
	Rust = 'rust',
	SevenDaysToDie = 'seven_days_to_die',
	Palworld = 'palworld',
	ProjectZomboid = 'project_zomboid',
	Enshrouded = 'enshrouded',
	VRising = 'v_rising',
	ConanExiles = 'conan_exiles',
	Dayz = 'dayz',
	CounterStrike = 'counter_strike',
	TeamFortress2 = 'team_fortress_2',
	GarrysMod = 'garrys_mod',
	Unturned = 'unturned',
	Left4Dead2 = 'left_4_dead_2',
	Squad = 'squad',
	InsurgencySandstorm = 'insurgency_sandstorm',
	Mordhau = 'mordhau',
	ArmaReforger = 'arma_reforger',
	Soulmask = 'soulmask',
	AbioticFactor = 'abiotic_factor',
	SpaceEngineers = 'space_engineers',
	TheForest = 'the_forest',
	SonsOfTheForest = 'sons_of_the_forest',
	Steam = 'steam'
}

/** AcceptInviteRequest */
export interface AcceptInviteRequest {
	/**
	 * Token
	 * @maxLength 200
	 */
	token: string;
	/**
	 * Password
	 * @maxLength 1000
	 */
	password: string;
}

/**
 * ArkServerInfo
 * ARK-specific server information (Survival Evolved and Survival Ascended).
 */
export interface ArkServerInfo {
	/**
	 * Kind
	 * @default "ark"
	 */
	kind?: 'ark';
	status: ServerStatus;
	/** Latency */
	latency?: number | null;
	/** Version */
	version?: string | null;
	/** Server Name */
	server_name?: string | null;
	/** Description */
	description?: string | null;
	/** Icon */
	icon?: string | null;
	/** Mods */
	mods?: Record<string, any>[] | null;
	/** Game Mode */
	game_mode?: string | null;
	/** Map Name */
	map_name?: string | null;
	/** Password Protected */
	password_protected?: boolean | null;
	/** Anti Cheat Enabled */
	anti_cheat_enabled?: boolean | null;
	/** Players Online */
	players_online?: number | null;
	/** Players Max */
	players_max?: number | null;
	/** Player List */
	player_list?: string[] | null;
	/** Error Message */
	error_message?: string | null;
	/** Day Time */
	day_time?: string | null;
	/** Official */
	official?: boolean | null;
	/** Pve */
	pve?: boolean | null;
	/** Cluster Id */
	cluster_id?: string | null;
	/** Platform Type */
	platform_type?: string | null;
}

/** Backup */
export interface Backup {
	/** Path */
	path: string;
	/** File */
	file: string;
	/** Folder */
	folder: string;
	/** Size */
	size: number;
	/** Created */
	created: number;
	/**
	 * Gamefleet
	 * @default false
	 */
	gamefleet?: boolean;
}

/** BackupInfo */
export interface BackupInfo {
	/** Supported */
	supported: boolean;
	/** Reason */
	reason?: string | null;
	/** World */
	world?: string | null;
	/** Target */
	target?: string | null;
	/** Kind */
	kind?: 'dir' | 'files' | null;
	/** Accept */
	accept?: string | null;
	/** Hint */
	hint?: string | null;
	/**
	 * Running
	 * @default false
	 */
	running?: boolean;
	/**
	 * Locations
	 * @default []
	 */
	locations?: string[];
	/**
	 * Backups
	 * @default []
	 */
	backups?: Backup[];
	job?: BackupJob | null;
}

/**
 * BackupJob
 * A restore in progress or just finished (one per server, kept in memory).
 */
export interface BackupJob {
	/**
	 * Action
	 * @default "restore"
	 */
	action?: 'restore';
	/** Source */
	source: string;
	/** Phase */
	phase: 'preparing' | 'stopping' | 'snapshot' | 'applying' | 'starting' | 'done' | 'failed';
	/** Started At */
	started_at: number;
	/** Finished At */
	finished_at?: number | null;
	/** Error */
	error?: string | null;
	/** Warning */
	warning?: string | null;
	/** Snapshot */
	snapshot?: string | null;
	/**
	 * Restarted
	 * @default false
	 */
	restarted?: boolean;
}

/**
 * BaseServerInfo
 * Base model for live server information that all game servers should provide.
 */
export interface BaseServerInfo {
	/**
	 * Kind
	 * @default "base"
	 */
	kind?: 'base';
	status: ServerStatus;
	/** Latency */
	latency?: number | null;
	/** Version */
	version?: string | null;
	/** Server Name */
	server_name?: string | null;
	/** Description */
	description?: string | null;
	/** Icon */
	icon?: string | null;
	/** Mods */
	mods?: Record<string, any>[] | null;
	/** Game Mode */
	game_mode?: string | null;
	/** Map Name */
	map_name?: string | null;
	/** Password Protected */
	password_protected?: boolean | null;
	/** Anti Cheat Enabled */
	anti_cheat_enabled?: boolean | null;
	/** Players Online */
	players_online?: number | null;
	/** Players Max */
	players_max?: number | null;
	/** Player List */
	player_list?: string[] | null;
	/** Error Message */
	error_message?: string | null;
}

/** CodeRequest */
export interface CodeRequest {
	/**
	 * Code
	 * @maxLength 40
	 */
	code: string;
}

/** ComposeFile */
export interface ComposeFile {
	/** Path */
	path: string;
	/** Content */
	content: string;
}

/** ComposeFileUpdate */
export interface ComposeFileUpdate {
	/** Content */
	content: string;
}

/** ComposeInfo */
export interface ComposeInfo {
	/** Supported */
	supported: boolean;
	/** Reason */
	reason?: string | null;
	/** File */
	file?: string | null;
	/** Project */
	project?: string | null;
	/** Service */
	service?: string | null;
	/**
	 * Settings
	 * @default []
	 */
	settings?: ComposeSetting[];
	/**
	 * Pending
	 * @default []
	 */
	pending?: string[];
}

/**
 * ComposeSetting
 * A setting kept in the environment of the server's compose service.
 */
export interface ComposeSetting {
	/** Key */
	key: string;
	/** Label */
	label: string;
	/** Type */
	type: 'bool' | 'int' | 'float' | 'str' | 'enum' | 'secret';
	/**
	 * Description
	 * @default ""
	 */
	description?: string;
	/**
	 * Options
	 * @default []
	 */
	options?: string[];
	/**
	 * Group
	 * @default ""
	 */
	group?: string;
	/** Env */
	env: string;
	/** Value */
	value?: boolean | number | string | null;
	/** Readonly */
	readonly?: string | null;
	/** File Value */
	file_value?: boolean | number | string | null;
	/**
	 * Multiline
	 * @default false
	 */
	multiline?: boolean;
	/**
	 * Motd
	 * @default false
	 */
	motd?: boolean;
	/** Env File */
	env_file?: string | null;
	/**
	 * Is Set
	 * @default false
	 */
	is_set?: boolean;
	/**
	 * In Compose
	 * @default false
	 */
	in_compose?: boolean;
	/** File Key */
	file_key?: string | null;
	/**
	 * Drift
	 * @default false
	 */
	drift?: boolean;
}

/** ComposeUpdate */
export interface ComposeUpdate {
	/** Values */
	values: Record<string, boolean | number | string | null>;
}

/** ConfigFile */
export interface ConfigFile {
	/** Path */
	path: string;
	/** Label */
	label: string;
	/** Size */
	size: number;
}

/** ConfigInfo */
export interface ConfigInfo {
	/** Supported */
	supported: boolean;
	/** Reason */
	reason?: string | null;
	/** Settings File */
	settings_file?: string | null;
	/**
	 * Settings
	 * @default []
	 */
	settings?: SettingValue[];
	/**
	 * Files
	 * @default []
	 */
	files?: ConfigFile[];
	/**
	 * Restart Required Hint
	 * @default true
	 */
	restart_required_hint?: boolean;
	/**
	 * Restart Needed
	 * @default false
	 */
	restart_needed?: boolean;
	/** Edit When Stopped */
	edit_when_stopped?: string | null;
}

/** ContainerInfo */
export interface ContainerInfo {
	/** Id */
	id: string;
	/** Name */
	name: string;
	/** Image */
	image: string;
	/** State */
	state: string;
	/** Status */
	status: string;
	/** Ports */
	ports: PortBinding[];
	/** Mounts */
	mounts: ContainerMount[];
	/** Labels */
	labels: Record<string, string>;
	/** Compose Project */
	compose_project?: string | null;
	/** Compose Dir */
	compose_dir?: string | null;
}

/**
 * ContainerMount
 * A volume or bind mount of the container.
 */
export interface ContainerMount {
	/** Type */
	type: string;
	/** Source */
	source: string;
	/** Destination */
	destination: string;
}

/**
 * CreateJob
 * A creation in progress or just finished (kept in memory).
 */
export interface CreateJob {
	/** Id */
	id: string;
	/** Name */
	name: string;
	/** Folder */
	folder: string;
	/** Phase */
	phase: 'writing' | 'pulling' | 'creating' | 'starting' | 'waiting' | 'done' | 'failed';
	/** Progress */
	progress?: number | null;
	/** Started At */
	started_at: number;
	/** Finished At */
	finished_at?: number | null;
	/** Error */
	error?: string | null;
	/** Warning */
	warning?: string | null;
	/** Server Id */
	server_id?: string | null;
	/**
	 * Started
	 * @default false
	 */
	started?: boolean;
	/** Health */
	health?: string | null;
	/** Ready Hint */
	ready_hint?: string | null;
	/**
	 * Log
	 * @default []
	 */
	log?: string[];
}

/** CreatePreview */
export interface CreatePreview {
	/** Folder */
	folder: string;
	/** Project */
	project: string;
	/** Container Name */
	container_name: string;
	/** Compose */
	compose: string;
	/** Secrets */
	secrets: string[];
	/** Ports */
	ports: string[];
	/** Holders */
	holders: PortHolder[];
	/** Problems */
	problems: string[];
}

/** CreateRequest */
export interface CreateRequest {
	/** Template */
	template: string;
	/**
	 * Name
	 * @minLength 1
	 * @maxLength 100
	 */
	name: string;
	/** Slug */
	slug: string;
	/**
	 * Values
	 * @default {}
	 */
	values?: Record<string, string>;
	/** Tag */
	tag?: string | null;
	/** Port */
	port?: number | null;
	/**
	 * Eula
	 * @default false
	 */
	eula?: boolean;
	/**
	 * Is Public
	 * @default false
	 */
	is_public?: boolean;
	/**
	 * Start
	 * @default true
	 */
	start?: boolean;
	/**
	 * Stop Conflicting
	 * @default false
	 */
	stop_conflicting?: boolean;
}

/**
 * DetectedGame
 * What GameFleet thinks a container is, and how it would be imported.
 */
export interface DetectedGame {
	game: GameServerType;
	/** Confidence */
	confidence: string;
	/** Reasons */
	reasons: string[];
	/** Address */
	address: string;
	/** Port */
	port: number;
	/** Query Port */
	query_port?: number | null;
	/** Rcon Port */
	rcon_port?: number | null;
	/**
	 * Has Rcon Password
	 * @default false
	 */
	has_rcon_password?: boolean;
	/** Data Path */
	data_path?: string | null;
	/** World Path */
	world_path?: string | null;
	/** Name */
	name: string;
}

/** DiscoveredContainer */
export interface DiscoveredContainer {
	container: ContainerInfo;
	detected?: DetectedGame | null;
	/** Server Id */
	server_id?: string | null;
	/**
	 * Ignored
	 * @default false
	 */
	ignored?: boolean;
}

/** DockerStatus */
export interface DockerStatus {
	/** Available */
	available: boolean;
	/** Error */
	error?: string | null;
	/** Address */
	address: string;
}

/** DownloadToken */
export interface DownloadToken {
	/** Token */
	token: string;
	/** Expires At */
	expires_at: number;
}

/** DownloadTokenRequest */
export interface DownloadTokenRequest {
	/** Path */
	path: string;
}

/** Eula */
export interface Eula {
	/** Env */
	env: string;
	/**
	 * Value
	 * @default "TRUE"
	 */
	value?: string;
	/** Label */
	label: string;
	/** Url */
	url: string;
}

/**
 * FactorioServerInfo
 * Factorio-specific server information (fetched via RCON).
 */
export interface FactorioServerInfo {
	/**
	 * Kind
	 * @default "factorio"
	 */
	kind?: 'factorio';
	status: ServerStatus;
	/** Latency */
	latency?: number | null;
	/** Version */
	version?: string | null;
	/** Server Name */
	server_name?: string | null;
	/** Description */
	description?: string | null;
	/** Icon */
	icon?: string | null;
	/** Mods */
	mods?: Record<string, any>[] | null;
	/** Game Mode */
	game_mode?: string | null;
	/** Map Name */
	map_name?: string | null;
	/** Password Protected */
	password_protected?: boolean | null;
	/** Anti Cheat Enabled */
	anti_cheat_enabled?: boolean | null;
	/** Players Online */
	players_online?: number | null;
	/** Players Max */
	players_max?: number | null;
	/** Player List */
	player_list?: string[] | null;
	/** Error Message */
	error_message?: string | null;
	/** Tags */
	tags?: string[] | null;
	/** Public */
	public?: boolean | null;
	/** Require User Verification */
	require_user_verification?: boolean | null;
	/** Allow Commands */
	allow_commands?: string | null;
	/** Game Time */
	game_time?: string | null;
	/** Evolution */
	evolution?: Record<string, number> | null;
	/** Seed */
	seed?: string | null;
}

/** FileCheck */
export interface FileCheck {
	/**
	 * Problems
	 * @default []
	 */
	problems?: FileProblem[];
}

/** FileContent */
export interface FileContent {
	/** Path */
	path: string;
	/** Content */
	content: string;
	/** Size */
	size: number;
}

/**
 * FileProblem
 * A spot the raw editor marks: 1-based line and column. Errors refuse a save, warnings only inform.
 */
export interface FileProblem {
	/** Line */
	line: number;
	/**
	 * Column
	 * @default 1
	 */
	column?: number;
	/** Message */
	message: string;
	/**
	 * Severity
	 * @default "error"
	 */
	severity?: 'error' | 'warning';
}

/** FileUpdate */
export interface FileUpdate {
	/** Path */
	path: string;
	/** Content */
	content: string;
}

/** FileWritten */
export interface FileWritten {
	/** Path */
	path: string;
	/** Size */
	size: number;
	/**
	 * Restart Needed
	 * @default true
	 */
	restart_needed?: boolean;
}

/** GameServerCreate */
export interface GameServerCreate {
	/** Name */
	name: string;
	game: GameServerType;
	/** Address */
	address: string;
	/**
	 * Port
	 * @min 1
	 * @max 65535
	 */
	port: number;
	/** Query Port */
	query_port?: number | null;
	/** Rcon Port */
	rcon_port?: number | null;
	/** Rcon Password */
	rcon_password?: string | null;
	/**
	 * Is Public
	 * @default false
	 */
	is_public?: boolean;
	/** Modpack Name */
	modpack_name?: string | null;
	/** Modpack Url */
	modpack_url?: string | null;
}

/**
 * GameServerPublic
 * API representation of a server: everything except secrets.
 */
export interface GameServerPublic {
	game: GameServerType;
	/**
	 * Name
	 * @maxLength 100
	 */
	name: string;
	/**
	 * Address
	 * @maxLength 100
	 */
	address: string;
	/**
	 * Port
	 * @min 1
	 * @max 65535
	 */
	port: number;
	/** Query Port */
	query_port?: number | null;
	/** Rcon Port */
	rcon_port?: number | null;
	/**
	 * Source
	 * @maxLength 20
	 * @default "manual"
	 */
	source?: string;
	/** Container Name */
	container_name?: string | null;
	/** Data Path */
	data_path?: string | null;
	/** World Path */
	world_path?: string | null;
	/**
	 * Is Public
	 * @default false
	 */
	is_public?: boolean;
	/** Modpack Name */
	modpack_name?: string | null;
	/** Modpack Version */
	modpack_version?: string | null;
	/** Modpack Url */
	modpack_url?: string | null;
	/** Modpack Icon */
	modpack_icon?: string | null;
	/** Modpack Source */
	modpack_source?: string | null;
	/** Id */
	id: string;
	/**
	 * Has Rcon
	 * @default false
	 */
	has_rcon?: boolean;
}

/** GameServerUpdate */
export interface GameServerUpdate {
	/** Name */
	name?: string | null;
	game?: GameServerType | null;
	/** Address */
	address?: string | null;
	/** Port */
	port?: number | null;
	/** Query Port */
	query_port?: number | null;
	/** Rcon Port */
	rcon_port?: number | null;
	/** Rcon Password */
	rcon_password?: string | null;
	/** Is Public */
	is_public?: boolean | null;
	/** Modpack Name */
	modpack_name?: string | null;
	/** Modpack Url */
	modpack_url?: string | null;
}

/** GameTypeInfo */
export interface GameTypeInfo {
	type: GameServerType;
	/** Label */
	label: string;
	protocol: QueryProtocol;
	/** Default Port */
	default_port: number;
	/** Default Query Port */
	default_query_port: number | null;
	/** Default Rcon Port */
	default_rcon_port: number | null;
	/** Needs Rcon */
	needs_rcon: boolean;
}

/** HTTPValidationError */
export interface HTTPValidationError {
	/** Detail */
	detail?: ValidationError[];
}

/**
 * HostSettingsBase
 * Settings of this GameFleet installation, edited on the Settings page (one row).
 */
export interface HostSettingsBase {
	/**
	 * Servers Dir
	 * @default "/opt"
	 */
	servers_dir?: string | null;
	/**
	 * Owner Uid
	 * @min 0
	 * @max 65535
	 * @default 1000
	 */
	owner_uid?: number;
	/**
	 * Owner Gid
	 * @min 0
	 * @max 65535
	 * @default 1000
	 */
	owner_gid?: number;
	/** Public Address */
	public_address?: string | null;
	/**
	 * Default Memory Gb
	 * @min 1
	 * @max 256
	 * @default 4
	 */
	default_memory_gb?: number;
	/** Cpu Limit */
	cpu_limit?: number | null;
	/**
	 * Restart Policy
	 * @maxLength 20
	 * @default "unless-stopped"
	 */
	restart_policy?: string;
	/**
	 * Stop Grace Seconds
	 * @min 10
	 * @max 3600
	 * @default 60
	 */
	stop_grace_seconds?: number;
	/**
	 * Timezone
	 * @maxLength 60
	 * @default "UTC"
	 */
	timezone?: string;
}

/**
 * HostStats
 * Resource usage of the container behind a server. Sampled on demand and cached for a few seconds.
 */
export interface HostStats {
	/** Container Name */
	container_name: string;
	/** State */
	state: string;
	/** Status */
	status: string;
	/** Started At */
	started_at?: string | null;
	/** Cpu Percent */
	cpu_percent?: number | null;
	/** Cpu Share */
	cpu_share?: number | null;
	/** Cpu Limit */
	cpu_limit?: number | null;
	/**
	 * Cpu Limited
	 * @default false
	 */
	cpu_limited?: boolean;
	/** Host Threads */
	host_threads?: number | null;
	/** Host Cores */
	host_cores?: number | null;
	/** Host Cpu Percent */
	host_cpu_percent?: number | null;
	/** Host Memory Used */
	host_memory_used?: number | null;
	/** Host Memory Total */
	host_memory_total?: number | null;
	/** Memory Used */
	memory_used?: number | null;
	/** Memory Limit */
	memory_limit?: number | null;
	/** Data Size */
	data_size?: number | null;
	/** World Size */
	world_size?: number | null;
	/** Sizes Sampled At */
	sizes_sampled_at?: number | null;
	/** Sampled At */
	sampled_at: number;
	/** Error */
	error?: string | null;
	/** Compose Project */
	compose_project?: string | null;
	/** Compose Dir */
	compose_dir?: string | null;
}

/** ImageTag */
export interface ImageTag {
	/** Tag */
	tag: string;
	/** Label */
	label: string;
	/** Hint */
	hint?: string | null;
}

/** ImportRequest */
export interface ImportRequest {
	/** Container Name */
	container_name: string;
	game?: GameServerType | null;
	/** Name */
	name?: string | null;
}

/** InviteInfo */
export interface InviteInfo {
	/** Username */
	username: string;
	/** Expires At */
	expires_at: number;
	/** Password Min Length */
	password_min_length: number;
}

/** InviteRequest */
export interface InviteRequest {
	/**
	 * Token
	 * @maxLength 200
	 */
	token: string;
}

/** LoginRequest */
export interface LoginRequest {
	/**
	 * Username
	 * @maxLength 200
	 */
	username: string;
	/**
	 * Password
	 * @maxLength 1000
	 */
	password: string;
}

/**
 * LoginResult
 * `totp`: send a code with the challenge to `loginSecondFactor`. `enroll`: no authenticator yet. Show
 * `totp_uri` as a QR code (or `totp_secret` to type in) and send its first code with the challenge.
 * `ok`: signed in with `token`. After an enrollment `recovery_codes` holds the codes, shown only this once.
 */
export interface LoginResult {
	/** Status */
	status: 'ok' | 'totp' | 'enroll';
	/** Username */
	username: string;
	/** Token */
	token?: string | null;
	/** Expires At */
	expires_at?: number | null;
	/** Challenge */
	challenge?: string | null;
	/** Totp Secret */
	totp_secret?: string | null;
	/** Totp Uri */
	totp_uri?: string | null;
	/** Recovery Codes */
	recovery_codes?: string[] | null;
}

/**
 * MinecraftServerInfo
 * Minecraft-specific server information (Java and Bedrock editions).
 */
export interface MinecraftServerInfo {
	/**
	 * Kind
	 * @default "minecraft"
	 */
	kind?: 'minecraft';
	status: ServerStatus;
	/** Latency */
	latency?: number | null;
	/** Version */
	version?: string | null;
	/** Server Name */
	server_name?: string | null;
	/** Description */
	description?: string | null;
	/** Icon */
	icon?: string | null;
	/** Mods */
	mods?: Record<string, any>[] | null;
	/** Game Mode */
	game_mode?: string | null;
	/** Map Name */
	map_name?: string | null;
	/** Password Protected */
	password_protected?: boolean | null;
	/** Anti Cheat Enabled */
	anti_cheat_enabled?: boolean | null;
	/** Players Online */
	players_online?: number | null;
	/** Players Max */
	players_max?: number | null;
	/** Player List */
	player_list?: string[] | null;
	/** Error Message */
	error_message?: string | null;
	/** Edition */
	edition?: string | null;
	/** Protocol */
	protocol?: number | null;
	/** Enforces Secure Chat */
	enforces_secure_chat?: boolean | null;
}

/** ModrinthPack */
export interface ModrinthPack {
	/** Slug */
	slug: string;
	/** Title */
	title: string;
	/**
	 * Description
	 * @default ""
	 */
	description?: string;
	/** Icon Url */
	icon_url?: string | null;
	/**
	 * Downloads
	 * @default 0
	 */
	downloads?: number;
	/**
	 * Versions
	 * @default []
	 */
	versions?: string[];
}

/** Option */
export interface Option {
	/** Value */
	value: string;
	/** Label */
	label?: string | null;
	/** Hint */
	hint?: string | null;
}

/** PlayerChange */
export interface PlayerChange {
	/** List */
	list: 'whitelist' | 'ops' | 'banned';
	/** Action */
	action: 'add' | 'remove';
	/**
	 * Name
	 * @pattern ^[A-Za-z0-9_]{1,16}$
	 */
	name: string;
}

/** PlayerEntry */
export interface PlayerEntry {
	/** Name */
	name: string;
	/** Uuid */
	uuid?: string | null;
	/** Level */
	level?: number | null;
	/** Reason */
	reason?: string | null;
	/** Created */
	created?: string | null;
	/** Expires */
	expires?: string | null;
}

/**
 * PlayerLists
 * whitelist.json, ops.json and banned-players.json of a Minecraft (Java) server: the files are the
 * source of truth, in-game commands and this page change the same lists.
 */
export interface PlayerLists {
	/** Supported */
	supported: boolean;
	/** Reason */
	reason?: string | null;
	/**
	 * Running
	 * @default false
	 */
	running?: boolean;
	/** Whitelist Enabled */
	whitelist_enabled?: boolean | null;
	/**
	 * Whitelist
	 * @default []
	 */
	whitelist?: PlayerEntry[];
	/**
	 * Ops
	 * @default []
	 */
	ops?: PlayerEntry[];
	/**
	 * Banned
	 * @default []
	 */
	banned?: PlayerEntry[];
	/**
	 * Warnings
	 * @default []
	 */
	warnings?: string[];
}

/** PortBinding */
export interface PortBinding {
	/** Container Port */
	container_port: number;
	/** Host Port */
	host_port?: number | null;
	/** Protocol */
	protocol: string;
}

/** PortConflict */
export interface PortConflict {
	/** Container Name */
	container_name: string;
	/** Ports */
	ports: string[];
	/** Server Id */
	server_id?: string | null;
	/** Server Name */
	server_name?: string | null;
}

/**
 * PortHolder
 * Another container that publishes one of the new server's host ports.
 */
export interface PortHolder {
	/** Container Name */
	container_name: string;
	/** Server Id */
	server_id?: string | null;
	/** Server Name */
	server_name?: string | null;
	/** Running */
	running: boolean;
	/** Ports */
	ports: string[];
}

/** PowerConflict */
export interface PowerConflict {
	detail: PowerConflictDetail;
}

/** PowerConflictDetail */
export interface PowerConflictDetail {
	/** Message */
	message: string;
	/** Conflicts */
	conflicts: PortConflict[];
}

/** PowerRequest */
export interface PowerRequest {
	/** Action */
	action: 'start' | 'stop' | 'restart';
	/**
	 * Stop Conflicting
	 * @default false
	 */
	stop_conflicting?: boolean;
}

/** RecoveryCodes */
export interface RecoveryCodes {
	/** Recovery Codes */
	recovery_codes: string[];
}

/** RecreateRequest */
export interface RecreateRequest {
	/**
	 * Stop Conflicting
	 * @default false
	 */
	stop_conflicting?: boolean;
}

/** RestoreRequest */
export interface RestoreRequest {
	/** Path */
	path: string;
	/**
	 * Keep Copy
	 * @default true
	 */
	keep_copy?: boolean;
}

/**
 * SatisfactoryServerInfo
 * Satisfactory-specific server information.
 */
export interface SatisfactoryServerInfo {
	/**
	 * Kind
	 * @default "satisfactory"
	 */
	kind?: 'satisfactory';
	status: ServerStatus;
	/** Latency */
	latency?: number | null;
	/** Version */
	version?: string | null;
	/** Server Name */
	server_name?: string | null;
	/** Description */
	description?: string | null;
	/** Icon */
	icon?: string | null;
	/** Mods */
	mods?: Record<string, any>[] | null;
	/** Game Mode */
	game_mode?: string | null;
	/** Map Name */
	map_name?: string | null;
	/** Password Protected */
	password_protected?: boolean | null;
	/** Anti Cheat Enabled */
	anti_cheat_enabled?: boolean | null;
	/** Players Online */
	players_online?: number | null;
	/** Players Max */
	players_max?: number | null;
	/** Player List */
	player_list?: string[] | null;
	/** Error Message */
	error_message?: string | null;
	/** Session Name */
	session_name?: string | null;
	/** Tech Tier */
	tech_tier?: number | null;
	/** Game Phase */
	game_phase?: string | null;
	/** Total Game Duration */
	total_game_duration?: number | null;
	/** Avg Tick Rate */
	avg_tick_rate?: number | null;
	/** Is Paused */
	is_paused?: boolean | null;
}

/** SecondFactorRequest */
export interface SecondFactorRequest {
	/**
	 * Challenge
	 * @maxLength 2000
	 */
	challenge: string;
	/**
	 * Code
	 * @maxLength 40
	 */
	code: string;
}

/** SecurityInfo */
export interface SecurityInfo {
	/** Totp Enabled */
	totp_enabled: boolean;
	/** Recovery Codes Left */
	recovery_codes_left: number;
	/** Session Hours */
	session_hours: number;
}

/** SessionInfo */
export interface SessionInfo {
	/** Auth Enabled */
	auth_enabled: boolean;
	/** Username */
	username?: string | null;
	/** Admin */
	admin: boolean;
	/** Dev */
	dev: boolean;
}

/** SettingValue */
export interface SettingValue {
	/** Key */
	key: string;
	/** Label */
	label: string;
	/** Type */
	type: 'bool' | 'int' | 'float' | 'str' | 'enum' | 'secret';
	/**
	 * Description
	 * @default ""
	 */
	description?: string;
	/**
	 * Options
	 * @default []
	 */
	options?: string[];
	/**
	 * Group
	 * @default ""
	 */
	group?: string;
	/** Value */
	value?: boolean | number | string | null;
	/** Env Override */
	env_override?: string | null;
	/** Locked */
	locked?: string | null;
}

/** SettingsUpdate */
export interface SettingsUpdate {
	/** Values */
	values: Record<string, boolean | number | string | null>;
}

/** SettingsView */
export interface SettingsView {
	/**
	 * Servers Dir
	 * @default "/opt"
	 */
	servers_dir?: string | null;
	/**
	 * Owner Uid
	 * @min 0
	 * @max 65535
	 * @default 1000
	 */
	owner_uid?: number;
	/**
	 * Owner Gid
	 * @min 0
	 * @max 65535
	 * @default 1000
	 */
	owner_gid?: number;
	/** Public Address */
	public_address?: string | null;
	/**
	 * Default Memory Gb
	 * @min 1
	 * @max 256
	 * @default 4
	 */
	default_memory_gb?: number;
	/** Cpu Limit */
	cpu_limit?: number | null;
	/**
	 * Restart Policy
	 * @maxLength 20
	 * @default "unless-stopped"
	 */
	restart_policy?: string;
	/**
	 * Stop Grace Seconds
	 * @min 10
	 * @max 3600
	 * @default 60
	 */
	stop_grace_seconds?: number;
	/**
	 * Timezone
	 * @maxLength 60
	 * @default "UTC"
	 */
	timezone?: string;
	/** Servers Dir Problem */
	servers_dir_problem?: string | null;
}

/**
 * SteamServerInfo
 * Generic Steam / Source engine (A2S) server information.
 */
export interface SteamServerInfo {
	/**
	 * Kind
	 * @default "steam"
	 */
	kind?: 'steam';
	status: ServerStatus;
	/** Latency */
	latency?: number | null;
	/** Version */
	version?: string | null;
	/** Server Name */
	server_name?: string | null;
	/** Description */
	description?: string | null;
	/** Icon */
	icon?: string | null;
	/** Mods */
	mods?: Record<string, any>[] | null;
	/** Game Mode */
	game_mode?: string | null;
	/** Map Name */
	map_name?: string | null;
	/** Password Protected */
	password_protected?: boolean | null;
	/** Anti Cheat Enabled */
	anti_cheat_enabled?: boolean | null;
	/** Players Online */
	players_online?: number | null;
	/** Players Max */
	players_max?: number | null;
	/** Player List */
	player_list?: string[] | null;
	/** Error Message */
	error_message?: string | null;
	/** Game */
	game?: string | null;
	/** App Id */
	app_id?: number | null;
	/** Folder */
	folder?: string | null;
	/** Protocol */
	protocol?: number | null;
	/** Bot Count */
	bot_count?: number | null;
	/** Server Type */
	server_type?: string | null;
	/** Platform */
	platform?: string | null;
	/** Keywords */
	keywords?: string | null;
	/** Rules */
	rules?: Record<string, string> | null;
}

/** Template */
export interface Template {
	/** Id */
	id: string;
	game: GameServerType;
	/** Label */
	label: string;
	/** Description */
	description: string;
	/** Image */
	image: string;
	/**
	 * Tags
	 * @minItems 1
	 */
	tags: ImageTag[];
	/** Folder */
	folder: string;
	/** Data Path */
	data_path: string;
	/**
	 * Extra Volumes
	 * @default {}
	 */
	extra_volumes?: Record<string, string>;
	eula?: Eula | null;
	/**
	 * Ports
	 * @minItems 1
	 */
	ports: TemplatePort[];
	/** Port Env */
	port_env?: string | null;
	/**
	 * Stop Grace
	 * @min 0
	 * @max 3600
	 * @default 0
	 */
	stop_grace?: number;
	/**
	 * Variables
	 * @default []
	 */
	variables?: TemplateVariable[];
	/**
	 * Environment
	 * @default {}
	 */
	environment?: Record<string, string>;
	/**
	 * Settings Env
	 * @default {}
	 */
	settings_env?: Record<string, 'owner_uid' | 'owner_gid' | 'timezone'>;
	/**
	 * Memory Overhead
	 * @min 0
	 * @max 2
	 * @default 0.25
	 */
	memory_overhead?: number;
	/**
	 * Tty
	 * @default false
	 */
	tty?: boolean;
	/**
	 * Stdin Open
	 * @default false
	 */
	stdin_open?: boolean;
	/** Ready Hint */
	ready_hint?: string | null;
}

/** TemplatePort */
export interface TemplatePort {
	/** Name */
	name: string;
	/**
	 * Port
	 * @min 1
	 * @max 65535
	 */
	port: number;
	/**
	 * Protocol
	 * @default "tcp"
	 */
	protocol?: 'tcp' | 'udp';
	/**
	 * Publish
	 * @default true
	 */
	publish?: boolean;
	/**
	 * Follows
	 * @default false
	 */
	follows?: boolean;
}

/** TemplateVariable */
export interface TemplateVariable {
	/** Env */
	env: string;
	/** Label */
	label: string;
	/**
	 * Type
	 * @default "text"
	 */
	type?: 'text' | 'number' | 'select' | 'boolean' | 'memory' | 'secret' | 'modrinth-modpack';
	/** Default */
	default?: string | null;
	/**
	 * Options
	 * @default []
	 */
	options?: Option[];
	/** Help */
	help?: string | null;
	/** Placeholder */
	placeholder?: string | null;
	/**
	 * Required
	 * @default false
	 */
	required?: boolean;
	/**
	 * Advanced
	 * @default false
	 */
	advanced?: boolean;
	/** Pattern */
	pattern?: string | null;
	/** Suggest */
	suggest?: 'minecraft-versions' | null;
	/**
	 * Show If
	 * @default {}
	 */
	show_if?: Record<string, string[]>;
	/**
	 * Settings
	 * @default true
	 */
	settings?: boolean;
	/** Group */
	group?: string | null;
}

/** ValidationError */
export interface ValidationError {
	/** Location */
	loc: (string | number)[];
	/** Message */
	msg: string;
	/** Error Type */
	type: string;
	/** Input */
	input?: any;
	/** Context */
	ctx?: object;
}

export type QueryParamsType = Record<string | number, any>;
export type ResponseFormat = keyof Omit<Body, 'body' | 'bodyUsed'>;

export interface FullRequestParams extends Omit<RequestInit, 'body'> {
	/** set parameter to `true` for call `securityWorker` for this request */
	secure?: boolean;
	/** request path */
	path: string;
	/** content type of request body */
	type?: ContentType;
	/** query params */
	query?: QueryParamsType;
	/** format of response (i.e. response.json() -> format: "json") */
	format?: ResponseFormat;
	/** request body */
	body?: unknown;
	/** base url */
	baseUrl?: string;
	/** request cancellation token */
	cancelToken?: CancelToken;
}

export type RequestParams = Omit<FullRequestParams, 'body' | 'method' | 'query' | 'path'>;

export interface ApiConfig<SecurityDataType = unknown> {
	baseUrl?: string;
	baseApiParams?: Omit<RequestParams, 'baseUrl' | 'cancelToken' | 'signal'>;
	securityWorker?: (
		securityData: SecurityDataType | null
	) => Promise<RequestParams | void> | RequestParams | void;
	customFetch?: typeof fetch;
}

export interface HttpResponse<D extends unknown, E extends unknown = unknown> extends Response {
	data: D;
	error: E;
}

type CancelToken = Symbol | string | number;

export enum ContentType {
	Json = 'application/json',
	JsonApi = 'application/vnd.api+json',
	FormData = 'multipart/form-data',
	UrlEncoded = 'application/x-www-form-urlencoded',
	Text = 'text/plain'
}

export class HttpClient<SecurityDataType = unknown> {
	public baseUrl: string = '';
	private securityData: SecurityDataType | null = null;
	private securityWorker?: ApiConfig<SecurityDataType>['securityWorker'];
	private abortControllers = new Map<CancelToken, AbortController>();
	private customFetch = (...fetchParams: Parameters<typeof fetch>) => fetch(...fetchParams);

	private baseApiParams: RequestParams = {
		credentials: 'same-origin',
		headers: {},
		redirect: 'follow',
		referrerPolicy: 'no-referrer'
	};

	constructor(apiConfig: ApiConfig<SecurityDataType> = {}) {
		Object.assign(this, apiConfig);
	}

	public setSecurityData = (data: SecurityDataType | null) => {
		this.securityData = data;
	};

	protected encodeQueryParam(key: string, value: any) {
		const encodedKey = encodeURIComponent(key);
		return `${encodedKey}=${encodeURIComponent(typeof value === 'number' ? value : `${value}`)}`;
	}

	protected addQueryParam(query: QueryParamsType, key: string) {
		return this.encodeQueryParam(key, query[key]);
	}

	protected addArrayQueryParam(query: QueryParamsType, key: string) {
		const value = query[key];
		return value.map((v: any) => this.encodeQueryParam(key, v)).join('&');
	}

	protected toQueryString(rawQuery?: QueryParamsType): string {
		const query = rawQuery || {};
		const keys = Object.keys(query).filter((key) => 'undefined' !== typeof query[key]);
		return keys
			.map((key) =>
				Array.isArray(query[key])
					? this.addArrayQueryParam(query, key)
					: this.addQueryParam(query, key)
			)
			.join('&');
	}

	protected addQueryParams(rawQuery?: QueryParamsType): string {
		const queryString = this.toQueryString(rawQuery);
		return queryString ? `?${queryString}` : '';
	}

	private contentFormatters: Record<ContentType, (input: any) => any> = {
		[ContentType.Json]: (input: any) =>
			input !== null && (typeof input === 'object' || typeof input === 'string')
				? JSON.stringify(input)
				: input,
		[ContentType.JsonApi]: (input: any) =>
			input !== null && (typeof input === 'object' || typeof input === 'string')
				? JSON.stringify(input)
				: input,
		[ContentType.Text]: (input: any) =>
			input !== null && typeof input !== 'string' ? JSON.stringify(input) : input,
		[ContentType.FormData]: (input: any) => {
			if (input instanceof FormData) {
				return input;
			}

			return Object.keys(input || {}).reduce((formData, key) => {
				const property = input[key];
				formData.append(
					key,
					property instanceof Blob
						? property
						: typeof property === 'object' && property !== null
							? JSON.stringify(property)
							: `${property}`
				);
				return formData;
			}, new FormData());
		},
		[ContentType.UrlEncoded]: (input: any) => this.toQueryString(input)
	};

	protected mergeRequestParams(params1: RequestParams, params2?: RequestParams): RequestParams {
		return {
			...this.baseApiParams,
			...params1,
			...(params2 || {}),
			headers: {
				...(this.baseApiParams.headers || {}),
				...(params1.headers || {}),
				...((params2 && params2.headers) || {})
			}
		};
	}

	protected createAbortSignal = (cancelToken: CancelToken): AbortSignal | undefined => {
		if (this.abortControllers.has(cancelToken)) {
			const abortController = this.abortControllers.get(cancelToken);
			if (abortController) {
				return abortController.signal;
			}
			return void 0;
		}

		const abortController = new AbortController();
		this.abortControllers.set(cancelToken, abortController);
		return abortController.signal;
	};

	public abortRequest = (cancelToken: CancelToken) => {
		const abortController = this.abortControllers.get(cancelToken);

		if (abortController) {
			abortController.abort();
			this.abortControllers.delete(cancelToken);
		}
	};

	public request = async <T = any, E = any>({
		body,
		secure,
		path,
		type,
		query,
		format,
		baseUrl,
		cancelToken,
		...params
	}: FullRequestParams): Promise<HttpResponse<T, E>> => {
		const secureParams =
			((typeof secure === 'boolean' ? secure : this.baseApiParams.secure) &&
				this.securityWorker &&
				(await this.securityWorker(this.securityData))) ||
			{};
		const requestParams = this.mergeRequestParams(params, secureParams);
		const queryString = query && this.toQueryString(query);
		const payloadFormatter = this.contentFormatters[type || ContentType.Json];
		const responseFormat = format || requestParams.format;

		return this.customFetch(
			`${baseUrl || this.baseUrl || ''}${path}${queryString ? `?${queryString}` : ''}`,
			{
				...requestParams,
				headers: {
					...(requestParams.headers || {}),
					...(type && type !== ContentType.FormData ? { 'Content-Type': type } : {})
				},
				signal: (cancelToken ? this.createAbortSignal(cancelToken) : requestParams.signal) || null,
				body: typeof body === 'undefined' || body === null ? null : payloadFormatter(body)
			}
		).then(async (response) => {
			const r = response as HttpResponse<T, E>;
			r.data = null as unknown as T;
			r.error = null as unknown as E;

			const responseToParse = responseFormat ? response.clone() : response;
			const data = !responseFormat
				? r
				: await responseToParse[responseFormat]()
						.then((data) => {
							if (r.ok) {
								r.data = data;
							} else {
								r.error = data;
							}
							return r;
						})
						.catch((e) => {
							r.error = e;
							return r;
						});

			if (cancelToken) {
				this.abortControllers.delete(cancelToken);
			}

			if (!response.ok) throw data;
			return data;
		});
	};
}

/**
 * @title Game Server Dashboard API
 * @version 2.6.2
 *
 * API for managing and monitoring game servers
 */
export class Api<SecurityDataType extends unknown> extends HttpClient<SecurityDataType> {
	/**
	 * @description Get the game servers the caller may see: all of them when logged in, the public ones otherwise.
	 *
	 * @tags servers
	 * @name GetServers
	 * @summary Get Servers
	 * @request GET:/api/servers
	 * @secure
	 */
	getServers = (params: RequestParams = {}) =>
		this.request<GameServerPublic[], any>({
			path: `/api/servers`,
			method: 'GET',
			secure: true,
			format: 'json',
			...params
		});

	/**
	 * @description Create a new game server.
	 *
	 * @tags servers
	 * @name PostServer
	 * @summary Post Server
	 * @request POST:/api/servers
	 * @secure
	 */
	postServer = (data: GameServerCreate, params: RequestParams = {}) =>
		this.request<GameServerPublic, HTTPValidationError>({
			path: `/api/servers`,
			method: 'POST',
			body: data,
			secure: true,
			type: ContentType.Json,
			format: 'json',
			...params
		});

	/**
	 * @description Create the server in the background. Follow it with /jobs/{id}.
	 *
	 * @tags create
	 * @name CreateServer
	 * @summary Create
	 * @request POST:/api/create
	 * @secure
	 */
	createServer = (data: CreateRequest, params: RequestParams = {}) =>
		this.request<CreateJob, HTTPValidationError>({
			path: `/api/create`,
			method: 'POST',
			body: data,
			secure: true,
			type: ContentType.Json,
			format: 'json',
			...params
		});

	/**
	 * @description Settings of this GameFleet installation and whether new servers can be created with them.
	 *
	 * @tags settings
	 * @name GetHostSettings
	 * @summary Get Settings
	 * @request GET:/api/settings
	 * @secure
	 */
	getHostSettings = (params: RequestParams = {}) =>
		this.request<SettingsView, any>({
			path: `/api/settings`,
			method: 'GET',
			secure: true,
			format: 'json',
			...params
		});

	/**
	 * No description
	 *
	 * @tags settings
	 * @name UpdateHostSettings
	 * @summary Update Settings
	 * @request PUT:/api/settings
	 * @secure
	 */
	updateHostSettings = (data: HostSettingsBase, params: RequestParams = {}) =>
		this.request<SettingsView, HTTPValidationError>({
			path: `/api/settings`,
			method: 'PUT',
			body: data,
			secure: true,
			type: ContentType.Json,
			format: 'json',
			...params
		});

	/**
	 * No description
	 *
	 * @name RootGet
	 * @summary Root
	 * @request GET:/
	 */
	rootGet = (params: RequestParams = {}) =>
		this.request<any, any>({
			path: `/`,
			method: 'GET',
			format: 'json',
			...params
		});

	login = {
		/**
		 * @description First step: the password. Answers with a challenge for the second factor, never with a session. Ten failures from one address (an IPv6 /64) block it for ten minutes (429 with Retry-After).
		 *
		 * @tags auth
		 * @name Login
		 * @summary Login
		 * @request POST:/api/auth/login
		 */
		login: (data: LoginRequest, params: RequestParams = {}) =>
			this.request<LoginResult, HTTPValidationError>({
				path: `/api/auth/login`,
				method: 'POST',
				body: data,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description Second step: a code from the authenticator (or a recovery code) for the challenge from `login`, or the first code of the new authenticator for the challenge from `acceptInvite`. Five wrong codes lock the user's second step for 15 minutes, doubling with every further lockout.
		 *
		 * @tags auth
		 * @name LoginSecondFactor
		 * @summary Login Second Factor
		 * @request POST:/api/auth/login/totp
		 */
		loginSecondFactor: (data: SecondFactorRequest, params: RequestParams = {}) =>
			this.request<LoginResult, HTTPValidationError>({
				path: `/api/auth/login/totp`,
				method: 'POST',
				body: data,
				type: ContentType.Json,
				format: 'json',
				...params
			})
	};
	invite = {
		/**
		 * @description Who an invite link is for. 410 for a link that is unknown, used, replaced or expired. Such attempts count towards the per-address sign-in limit.
		 *
		 * @tags auth
		 * @name GetInvite
		 * @summary Get Invite
		 * @request POST:/api/auth/invite
		 */
		getInvite: (data: InviteRequest, params: RequestParams = {}) =>
			this.request<InviteInfo, HTTPValidationError>({
				path: `/api/auth/invite`,
				method: 'POST',
				body: data,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description Choose the password for an invite. Answers like `login` for a user without authenticator (`enroll` with QR data). The password and the authenticator take effect once `loginSecondFactor` accepts the first code. 400 for a password that is too weak, 410 for an unusable invite.
		 *
		 * @tags auth
		 * @name AcceptInvite
		 * @summary Accept Invite
		 * @request POST:/api/auth/invite/accept
		 */
		acceptInvite: (data: AcceptInviteRequest, params: RequestParams = {}) =>
			this.request<LoginResult, HTTPValidationError>({
				path: `/api/auth/invite/accept`,
				method: 'POST',
				body: data,
				type: ContentType.Json,
				format: 'json',
				...params
			})
	};
	me = {
		/**
		 * @description Who the caller is: a visitor, a logged-in user, or anyone with login disabled. 401 for a rejected token.
		 *
		 * @tags auth
		 * @name GetSession
		 * @summary Me
		 * @request GET:/api/auth/me
		 * @secure
		 */
		getSession: (params: RequestParams = {}) =>
			this.request<SessionInfo, any>({
				path: `/api/auth/me`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			})
	};
	security = {
		/**
		 * @description Second factor and session length of the signed-in user.
		 *
		 * @tags auth
		 * @name GetSecurity
		 * @summary Security
		 * @request GET:/api/auth/security
		 * @secure
		 */
		getSecurity: (params: RequestParams = {}) =>
			this.request<SecurityInfo, any>({
				path: `/api/auth/security`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			})
	};
	recoveryCodes = {
		/**
		 * @description Replace all recovery codes. Needs a current code from the authenticator.
		 *
		 * @tags auth
		 * @name RenewRecoveryCodes
		 * @summary Renew Recovery Codes
		 * @request POST:/api/auth/recovery-codes
		 * @secure
		 */
		renewRecoveryCodes: (data: CodeRequest, params: RequestParams = {}) =>
			this.request<RecoveryCodes, HTTPValidationError>({
				path: `/api/auth/recovery-codes`,
				method: 'POST',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			})
	};
	logoutAll = {
		/**
		 * @description End every session of the signed-in user, this one included.
		 *
		 * @tags auth
		 * @name LogoutEverywhere
		 * @summary Logout Everywhere
		 * @request POST:/api/auth/logout-all
		 * @secure
		 */
		logoutEverywhere: (params: RequestParams = {}) =>
			this.request<void, any>({
				path: `/api/auth/logout-all`,
				method: 'POST',
				secure: true,
				...params
			})
	};
	supportedTypes = {
		/**
		 * @description Get list of supported game server types.
		 *
		 * @tags servers
		 * @name GetSupportedServerTypes
		 * @summary Supported Types
		 * @request GET:/api/servers/supported_types
		 */
		getSupportedServerTypes: (params: RequestParams = {}) =>
			this.request<GameServerType[], any>({
				path: `/api/servers/supported_types`,
				method: 'GET',
				format: 'json',
				...params
			})
	};
	gameTypes = {
		/**
		 * @description Get supported game types with display labels and default ports (for forms).
		 *
		 * @tags servers
		 * @name GetGameTypes
		 * @summary Game Types
		 * @request GET:/api/servers/game-types
		 */
		getGameTypes: (params: RequestParams = {}) =>
			this.request<GameTypeInfo[], any>({
				path: `/api/servers/game-types`,
				method: 'GET',
				format: 'json',
				...params
			})
	};
	liveInfo = {
		/**
		 * @description Get live information for every visible server at once (queried concurrently).
		 *
		 * @tags servers
		 * @name GetAllServersLiveInfo
		 * @summary Get All Servers Live Info
		 * @request GET:/api/servers/live-info
		 * @secure
		 */
		getAllServersLiveInfo: (params: RequestParams = {}) =>
			this.request<
				Record<
					string,
					| ({
							kind: 'base';
					  } & BaseServerInfo)
					| ({
							kind: 'steam';
					  } & SteamServerInfo)
					| ({
							kind: 'minecraft';
					  } & MinecraftServerInfo)
					| ({
							kind: 'factorio';
					  } & FactorioServerInfo)
					| ({
							kind: 'satisfactory';
					  } & SatisfactoryServerInfo)
					| ({
							kind: 'ark';
					  } & ArkServerInfo)
				>,
				any
			>({
				path: `/api/servers/live-info`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			})
	};
	hostStats = {
		/**
		 * @description Container state and resource usage for every Docker-linked server (cached per container).
		 *
		 * @tags servers
		 * @name GetAllHostStats
		 * @summary Get All Host Stats
		 * @request GET:/api/servers/host-stats
		 * @secure
		 */
		getAllHostStats: (params: RequestParams = {}) =>
			this.request<Record<string, HostStats>, any>({
				path: `/api/servers/host-stats`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			})
	};
	byType = {
		/**
		 * @description Get the visible servers of a specific game type.
		 *
		 * @tags servers
		 * @name GetServersByType
		 * @summary Get Servers By Type
		 * @request GET:/api/servers/by-type/{server_type}
		 * @secure
		 */
		getServersByType: (serverType: GameServerType, params: RequestParams = {}) =>
			this.request<GameServerPublic[], HTTPValidationError>({
				path: `/api/servers/by-type/${serverType}`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			})
	};
	serverId = {
		/**
		 * @description Get a specific game server by ID.
		 *
		 * @tags servers
		 * @name GetServerById
		 * @summary Get Server
		 * @request GET:/api/servers/{server_id}
		 * @secure
		 */
		getServerById: (serverId: string, params: RequestParams = {}) =>
			this.request<GameServerPublic, HTTPValidationError>({
				path: `/api/servers/${serverId}`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description Update an existing game server (only fields that are sent are changed).
		 *
		 * @tags servers
		 * @name UpdateServer
		 * @summary Update Server
		 * @request PUT:/api/servers/{server_id}
		 * @secure
		 */
		updateServer: (serverId: string, data: GameServerUpdate, params: RequestParams = {}) =>
			this.request<GameServerPublic, HTTPValidationError>({
				path: `/api/servers/${serverId}`,
				method: 'PUT',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description Delete a game server. A Docker-linked server's container is hidden from discovery afterwards, or removed when asked to (the data directory and volumes are never touched).
		 *
		 * @tags servers
		 * @name DeleteServer
		 * @summary Delete Server
		 * @request DELETE:/api/servers/{server_id}
		 * @secure
		 */
		deleteServer: (
			serverId: string,
			query?: {
				/**
				 * Remove Container
				 * Also stop and remove the Docker container; its data stays
				 * @default false
				 */
				remove_container?: boolean;
			},
			params: RequestParams = {}
		) =>
			this.request<any, HTTPValidationError>({
				path: `/api/servers/${serverId}`,
				method: 'DELETE',
				query: query,
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description Container state, CPU, memory and data sizes of a Docker-linked server.
		 *
		 * @tags servers
		 * @name GetServerHostStats
		 * @summary Get Server Host Stats
		 * @request GET:/api/servers/{server_id}/host
		 * @secure
		 */
		getServerHostStats: (serverId: string, params: RequestParams = {}) =>
			this.request<HostStats, HTTPValidationError>({
				path: `/api/servers/${serverId}/host`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description Start, stop or restart the container behind a Docker-linked server. A start answers 409 with the containers that hold its host ports. Repeat it with `stop_conflicting` to stop those servers first.
		 *
		 * @tags servers
		 * @name PowerServer
		 * @summary Power Server
		 * @request POST:/api/servers/{server_id}/power
		 * @secure
		 */
		powerServer: (serverId: string, data: PowerRequest, params: RequestParams = {}) =>
			this.request<HostStats, PowerConflict | HTTPValidationError>({
				path: `/api/servers/${serverId}/power`,
				method: 'POST',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description Get live information for a server by its database ID.
		 *
		 * @tags servers
		 * @name GetServerLiveInfoById
		 * @summary Get Server Live Info By Id
		 * @request GET:/api/servers/{server_id}/live-info
		 * @secure
		 */
		getServerLiveInfoById: (serverId: string, params: RequestParams = {}) =>
			this.request<
				| ({
						kind: 'base';
				  } & BaseServerInfo)
				| ({
						kind: 'steam';
				  } & SteamServerInfo)
				| ({
						kind: 'minecraft';
				  } & MinecraftServerInfo)
				| ({
						kind: 'factorio';
				  } & FactorioServerInfo)
				| ({
						kind: 'satisfactory';
				  } & SatisfactoryServerInfo)
				| ({
						kind: 'ark';
				  } & ArkServerInfo),
				HTTPValidationError
			>({
				path: `/api/servers/${serverId}/live-info`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description The backups the server (or its mods) wrote, where the world they restore into lives, and the current job.
		 *
		 * @tags servers
		 * @name GetBackups
		 * @summary Get Backups
		 * @request GET:/api/servers/{server_id}/backups
		 * @secure
		 */
		getBackups: (serverId: string, params: RequestParams = {}) =>
			this.request<BackupInfo, HTTPValidationError>({
				path: `/api/servers/${serverId}/backups`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description The running or last finished restore of a server (in memory, cheap to poll).
		 *
		 * @tags servers
		 * @name GetBackupJob
		 * @summary Get Backup Job
		 * @request GET:/api/servers/{server_id}/backups/job
		 * @secure
		 */
		getBackupJob: (serverId: string, params: RequestParams = {}) =>
			this.request<BackupJob | null, HTTPValidationError>({
				path: `/api/servers/${serverId}/backups/job`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description Restore one of the listed backups. The server is stopped while it is applied and started again afterwards. Runs in the background. Poll the job.
		 *
		 * @tags servers
		 * @name RestoreBackup
		 * @summary Restore Backup
		 * @request POST:/api/servers/{server_id}/backups/restore
		 * @secure
		 */
		restoreBackup: (serverId: string, data: RestoreRequest, params: RequestParams = {}) =>
			this.request<BackupJob, HTTPValidationError>({
				path: `/api/servers/${serverId}/backups/restore`,
				method: 'POST',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description Replace the world with an uploaded archive or save file (raw request body), same sequence as a restore. Runs in the background. Poll the job.
		 *
		 * @tags servers
		 * @name RestoreUpload
		 * @summary Restore Upload
		 * @request POST:/api/servers/{server_id}/backups/upload
		 * @secure
		 */
		restoreUpload: (
			serverId: string,
			query: {
				/**
				 * Filename
				 * Name of the uploaded file; its extension tells the format
				 */
				filename: string;
				/**
				 * Keep Copy
				 * Keep a copy of the current world before it is replaced
				 * @default true
				 */
				keep_copy?: boolean;
			},
			data: File,
			params: RequestParams = {}
		) =>
			this.request<BackupJob, HTTPValidationError>({
				path: `/api/servers/${serverId}/backups/upload`,
				method: 'POST',
				query: query,
				body: data,
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description A ten-minute link token for one backup, so the download link carries no session token.
		 *
		 * @tags servers
		 * @name CreateDownloadToken
		 * @summary Create Download Token
		 * @request POST:/api/servers/{server_id}/backups/download-token
		 * @secure
		 */
		createDownloadToken: (
			serverId: string,
			data: DownloadTokenRequest,
			params: RequestParams = {}
		) =>
			this.request<DownloadToken, HTTPValidationError>({
				path: `/api/servers/${serverId}/backups/download-token`,
				method: 'POST',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description Download one of the listed backups. Needs a login, or `?dl=` from `createDownloadToken`.
		 *
		 * @tags servers
		 * @name DownloadBackup
		 * @summary Download Backup
		 * @request GET:/api/servers/{server_id}/backups/download
		 * @secure
		 */
		downloadBackup: (
			serverId: string,
			query: {
				/** Path */
				path: string;
				/** Dl */
				dl?: string | null;
			},
			params: RequestParams = {}
		) =>
			this.request<void, HTTPValidationError>({
				path: `/api/servers/${serverId}/backups/download`,
				method: 'GET',
				query: query,
				secure: true,
				...params
			}),

		/**
		 * @description The important settings of the server as a form, and the text files it may edit.
		 *
		 * @tags servers
		 * @name GetConfig
		 * @summary Get Config
		 * @request GET:/api/servers/{server_id}/config
		 * @secure
		 */
		getConfig: (serverId: string, params: RequestParams = {}) =>
			this.request<ConfigInfo, HTTPValidationError>({
				path: `/api/servers/${serverId}/config`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description Write changed settings into the settings file. The server reads them on its next start.
		 *
		 * @tags servers
		 * @name UpdateSettings
		 * @summary Update Settings
		 * @request PUT:/api/servers/{server_id}/config/settings
		 * @secure
		 */
		updateSettings: (serverId: string, data: SettingsUpdate, params: RequestParams = {}) =>
			this.request<ConfigInfo, HTTPValidationError>({
				path: `/api/servers/${serverId}/config/settings`,
				method: 'PUT',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description One of the listed text files (up to 1 MiB).
		 *
		 * @tags servers
		 * @name GetConfigFile
		 * @summary Get Config File
		 * @request GET:/api/servers/{server_id}/config/file
		 * @secure
		 */
		getConfigFile: (
			serverId: string,
			query: {
				/** Path */
				path: string;
			},
			params: RequestParams = {}
		) =>
			this.request<FileContent, HTTPValidationError>({
				path: `/api/servers/${serverId}/config/file`,
				method: 'GET',
				query: query,
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description Replace one of the listed text files. JSON files must parse.
		 *
		 * @tags servers
		 * @name UpdateConfigFile
		 * @summary Update Config File
		 * @request PUT:/api/servers/{server_id}/config/file
		 * @secure
		 */
		updateConfigFile: (serverId: string, data: FileUpdate, params: RequestParams = {}) =>
			this.request<FileWritten, HTTPValidationError>({
				path: `/api/servers/${serverId}/config/file`,
				method: 'PUT',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description Problems in an edited file (line and column), as the raw editor marks them. Nothing is written.
		 *
		 * @tags servers
		 * @name CheckConfigFile
		 * @summary Check Config File
		 * @request POST:/api/servers/{server_id}/config/file/check
		 * @secure
		 */
		checkConfigFile: (serverId: string, data: FileUpdate, params: RequestParams = {}) =>
			this.request<FileCheck, HTTPValidationError>({
				path: `/api/servers/${serverId}/config/file/check`,
				method: 'POST',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description Whitelist, operators and bans as the server keeps them, and what the container does to them on start.
		 *
		 * @tags servers
		 * @name GetPlayerLists
		 * @summary Get Player Lists
		 * @request GET:/api/servers/{server_id}/players
		 * @secure
		 */
		getPlayerLists: (serverId: string, params: RequestParams = {}) =>
			this.request<PlayerLists, HTTPValidationError>({
				path: `/api/servers/${serverId}/players`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description Add or remove a player: through the server console while it runs (applies at once), else in the file.
		 *
		 * @tags servers
		 * @name ChangePlayerList
		 * @summary Change Player List
		 * @request POST:/api/servers/{server_id}/players
		 * @secure
		 */
		changePlayerList: (serverId: string, data: PlayerChange, params: RequestParams = {}) =>
			this.request<PlayerLists, HTTPValidationError>({
				path: `/api/servers/${serverId}/players`,
				method: 'POST',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description The settings kept in the environment of the server's compose service, and which ones are not applied yet.
		 *
		 * @tags servers
		 * @name GetCompose
		 * @summary Get Compose
		 * @request GET:/api/servers/{server_id}/compose
		 * @secure
		 */
		getCompose: (serverId: string, params: RequestParams = {}) =>
			this.request<ComposeInfo, HTTPValidationError>({
				path: `/api/servers/${serverId}/compose`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description Change variables in the compose file (null removes one). They apply when the container is recreated.
		 *
		 * @tags servers
		 * @name UpdateComposeSettings
		 * @summary Update Compose Settings
		 * @request PUT:/api/servers/{server_id}/compose/settings
		 * @secure
		 */
		updateComposeSettings: (serverId: string, data: ComposeUpdate, params: RequestParams = {}) =>
			this.request<ComposeInfo, HTTPValidationError>({
				path: `/api/servers/${serverId}/compose/settings`,
				method: 'PUT',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * No description
		 *
		 * @tags servers
		 * @name GetComposeFile
		 * @summary Get Compose File
		 * @request GET:/api/servers/{server_id}/compose/file
		 * @secure
		 */
		getComposeFile: (serverId: string, params: RequestParams = {}) =>
			this.request<ComposeFile, HTTPValidationError>({
				path: `/api/servers/${serverId}/compose/file`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description Replace the compose file. `docker compose config` must accept it. The old one is kept as .gamefleet-bak.
		 *
		 * @tags servers
		 * @name UpdateComposeFile
		 * @summary Update Compose File
		 * @request PUT:/api/servers/{server_id}/compose/file
		 * @secure
		 */
		updateComposeFile: (serverId: string, data: ComposeFileUpdate, params: RequestParams = {}) =>
			this.request<ComposeFile, HTTPValidationError>({
				path: `/api/servers/${serverId}/compose/file`,
				method: 'PUT',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description YAML problems of an edited compose file (line and column). `docker compose config` runs on save.
		 *
		 * @tags servers
		 * @name CheckComposeFile
		 * @summary Check Compose File
		 * @request POST:/api/servers/{server_id}/compose/file/check
		 * @secure
		 */
		checkComposeFile: (serverId: string, data: ComposeFileUpdate, params: RequestParams = {}) =>
			this.request<FileCheck, HTTPValidationError>({
				path: `/api/servers/${serverId}/compose/file/check`,
				method: 'POST',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			}),

		/**
		 * @description `docker compose up -d` for the server: applies the compose file and starts the container.
		 *
		 * @tags servers
		 * @name RecreateServer
		 * @summary Recreate Server
		 * @request POST:/api/servers/{server_id}/compose/recreate
		 * @secure
		 */
		recreateServer: (serverId: string, data: RecreateRequest, params: RequestParams = {}) =>
			this.request<HostStats, PowerConflictDetail | HTTPValidationError>({
				path: `/api/servers/${serverId}/compose/recreate`,
				method: 'POST',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			})
	};
	status = {
		/**
		 * @description Whether the backend can talk to the Docker daemon (needs /var/run/docker.sock mounted).
		 *
		 * @tags docker
		 * @name GetDockerStatus
		 * @summary Docker Status
		 * @request GET:/api/docker/status
		 * @secure
		 */
		getDockerStatus: (params: RequestParams = {}) =>
			this.request<DockerStatus, any>({
				path: `/api/docker/status`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			})
	};
	containers = {
		/**
		 * @description Every container on the host, regardless of state.
		 *
		 * @tags docker
		 * @name GetContainers
		 * @summary List Containers
		 * @request GET:/api/docker/containers
		 * @secure
		 */
		getContainers: (params: RequestParams = {}) =>
			this.request<ContainerInfo[], any>({
				path: `/api/docker/containers`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			})
	};
	discovered = {
		/**
		 * @description Containers that look like game servers, with the server they are linked to (if imported).
		 *
		 * @tags docker
		 * @name GetDiscoveredContainers
		 * @summary Discovered
		 * @request GET:/api/docker/discovered
		 * @secure
		 */
		getDiscoveredContainers: (params: RequestParams = {}) =>
			this.request<DiscoveredContainer[], any>({
				path: `/api/docker/discovered`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			})
	};
	import = {
		/**
		 * @description Import a discovered container as a server (or re-sync an already imported one).
		 *
		 * @tags docker
		 * @name ImportContainer
		 * @summary Import Container
		 * @request POST:/api/docker/import
		 * @secure
		 */
		importContainer: (data: ImportRequest, params: RequestParams = {}) =>
			this.request<GameServerPublic, HTTPValidationError>({
				path: `/api/docker/import`,
				method: 'POST',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			})
	};
	importAll = {
		/**
		 * @description Import every running container with a well-known game-server image that is not in the fleet yet.
		 *
		 * @tags docker
		 * @name ImportAllContainers
		 * @summary Import All
		 * @request POST:/api/docker/import-all
		 * @secure
		 */
		importAllContainers: (params: RequestParams = {}) =>
			this.request<GameServerPublic[], any>({
				path: `/api/docker/import-all`,
				method: 'POST',
				secure: true,
				format: 'json',
				...params
			})
	};
	ignored = {
		/**
		 * @description Hide a container from discovery.
		 *
		 * @tags docker
		 * @name IgnoreContainer
		 * @summary Ignore Container
		 * @request PUT:/api/docker/ignored/{container_name}
		 * @secure
		 */
		ignoreContainer: (containerName: string, params: RequestParams = {}) =>
			this.request<any, HTTPValidationError>({
				path: `/api/docker/ignored/${containerName}`,
				method: 'PUT',
				secure: true,
				format: 'json',
				...params
			}),

		/**
		 * @description Show a hidden container in discovery again.
		 *
		 * @tags docker
		 * @name UnignoreContainer
		 * @summary Unignore Container
		 * @request DELETE:/api/docker/ignored/{container_name}
		 * @secure
		 */
		unignoreContainer: (containerName: string, params: RequestParams = {}) =>
			this.request<any, HTTPValidationError>({
				path: `/api/docker/ignored/${containerName}`,
				method: 'DELETE',
				secure: true,
				format: 'json',
				...params
			})
	};
	templates = {
		/**
		 * @description The games GameFleet can create servers for.
		 *
		 * @tags create
		 * @name GetTemplates
		 * @summary Get Templates
		 * @request GET:/api/create/templates
		 * @secure
		 */
		getTemplates: (params: RequestParams = {}) =>
			this.request<Template[], any>({
				path: `/api/create/templates`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			})
	};
	preview = {
		/**
		 * @description The files a request would write and anything that stops it, without changing anything.
		 *
		 * @tags create
		 * @name PreviewCreate
		 * @summary Preview
		 * @request POST:/api/create/preview
		 * @secure
		 */
		previewCreate: (data: CreateRequest, params: RequestParams = {}) =>
			this.request<CreatePreview, HTTPValidationError>({
				path: `/api/create/preview`,
				method: 'POST',
				body: data,
				secure: true,
				type: ContentType.Json,
				format: 'json',
				...params
			})
	};
	jobs = {
		/**
		 * No description
		 *
		 * @tags create
		 * @name GetCreateJob
		 * @summary Get Job
		 * @request GET:/api/create/jobs/{job_id}
		 * @secure
		 */
		getCreateJob: (jobId: string, params: RequestParams = {}) =>
			this.request<CreateJob, HTTPValidationError>({
				path: `/api/create/jobs/${jobId}`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			})
	};
	minecraftVersions = {
		/**
		 * No description
		 *
		 * @tags create
		 * @name GetMinecraftVersions
		 * @summary Minecraft Versions
		 * @request GET:/api/create/minecraft-versions
		 * @secure
		 */
		getMinecraftVersions: (params: RequestParams = {}) =>
			this.request<string[], any>({
				path: `/api/create/minecraft-versions`,
				method: 'GET',
				secure: true,
				format: 'json',
				...params
			})
	};
	modrinthPacks = {
		/**
		 * @description Modpacks on Modrinth for the create wizard.
		 *
		 * @tags create
		 * @name SearchModrinthPacks
		 * @summary Modrinth Packs
		 * @request GET:/api/create/modrinth-packs
		 * @secure
		 */
		searchModrinthPacks: (
			query: {
				/**
				 * Q
				 * @minLength 2
				 * @maxLength 100
				 */
				q: string;
			},
			params: RequestParams = {}
		) =>
			this.request<ModrinthPack[], HTTPValidationError>({
				path: `/api/create/modrinth-packs`,
				method: 'GET',
				query: query,
				secure: true,
				format: 'json',
				...params
			})
	};
	game = {
		/**
		 * @description Serve cached game artwork: `poster` (portrait) or `hero` (wide banner).
		 *
		 * @tags games
		 * @name GetGameAsset
		 * @summary Get Game Asset
		 * @request GET:/api/games/{game}/{kind}
		 */
		getGameAsset: (game: GameServerType, kind: string, params: RequestParams = {}) =>
			this.request<void, HTTPValidationError>({
				path: `/api/games/${game}/${kind}`,
				method: 'GET',
				...params
			})
	};
}
