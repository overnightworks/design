<script lang="ts" module>
	import { SvelteMap } from 'svelte/reactivity';
	import type { AgentControlOutcome } from './types.ts';

	/** How long a row shows the outcome of a call, the same in every app. */
	export const outcomeMilliseconds = 4000;

	// The outcome each row's key has shown on this page, one memory for every control; page memory only.
	const shownOutcomes = new SvelteMap<string, AgentControlOutcome>();
	const outcomeShown = (key: string, outcome: AgentControlOutcome) => shownOutcomes.get(key) === outcome;
</script>

<script lang="ts">
	import AiMark from './AiMark.svelte';
	import FailBanner from './FailBanner.svelte';
	import TurnState from './TurnState.svelte';
	import type { AgentControlProps, AgentControlRefusal, AgentRow } from './types.ts';
	import WaitingDots from './WaitingDots.svelte';
	import type { Words as KitWords } from './words/de.ts';

	const refusalKeys = {
		'not-allowed': 'agent.notAllowed',
		'owner-absent': 'agent.ownerAbsent',
		'place-full': 'agent.placeFull',
		'agent-unavailable': 'agent.agentUnavailable',
		'try-again': 'agent.tryAgain',
		'not-everyone-agreed': 'agent.notEveryoneAgreed'
	} satisfies Record<AgentControlRefusal, keyof KitWords>;

	const dial = { cx: 12, cy: 12, r: 9 };
	const crossedPerson = {
		circle: { cx: 12, cy: 8, r: 3.5 },
		path: 'M5 20a7 7 0 0 1 9-6.7M19 19a7 7 0 0 0-1.2-3.3M3 3l18 18'
	};
	const outcomeDrawings = {
		'no-answer': { word: 'agent.noAnswer', circle: dial, path: 'M12 7v5l3 2' },
		busy: { word: 'agent.busy', circle: dial, path: 'M8 12h8' },
		'owner-absent': { word: 'agent.ownerAbsent', ...crossedPerson },
		'not-everyone-agreed': { word: 'agent.notEveryoneAgreed', ...crossedPerson }
	} satisfies Record<AgentControlOutcome, { word: keyof KitWords; circle: typeof dial; path: string }>;

	let { rows, full, onCall, onSendAway, refusal, words }: AgentControlProps = $props();

	// An ended row that has shown its outcome is drawn as the call key, or not at all.
	const shown = (row: AgentRow) => row.state === 'ended' && outcomeShown(row.key, row.outcome);
	const drawn = $derived(rows.filter((row) => !(row.state === 'ended' && !row.callsAgain && shown(row))));

	// A pre effect is torn down before the rows' actions, so their destroy() knows the control is going.
	let unmounting = false;
	$effect.pre(() => () => {
		unmounting = true;
	});

	// Runs for each drawn row: an ended state not yet shown starts the timer, any change of it stops the
	// timer, and the end of the timer marks the outcome as shown. A row drawn in another state forgets
	// what it showed, and a new display replaces what it showed before. A row that leaves the list while
	// its timer runs shows its outcome anew on its return; the control's unmount while a timer runs counts
	// the outcome as shown.
	function outcomeTimer(_row: HTMLElement, first: { key: string; outcome: AgentControlOutcome | undefined }) {
		const { key } = first;
		let outcome: AgentControlOutcome | undefined;
		let running: { outcome: AgentControlOutcome; timer: ReturnType<typeof setTimeout> } | undefined;
		function show(next: AgentControlOutcome | undefined) {
			outcome = next;
			if (!next) shownOutcomes.delete(key);
			else if (!outcomeShown(key, next)) {
				shownOutcomes.delete(key);
				running = { outcome: next, timer: setTimeout(() => end(next), outcomeMilliseconds) };
			}
		}
		function end(shownOutcome: AgentControlOutcome) {
			running = undefined;
			shownOutcomes.set(key, shownOutcome);
		}
		function stop() {
			clearTimeout(running?.timer);
			running = undefined;
		}
		show(first.outcome);
		return {
			update(next: { outcome: AgentControlOutcome | undefined }) {
				if (next.outcome === outcome) return;
				stop();
				show(next.outcome);
			},
			destroy() {
				const unshown = running?.outcome;
				stop();
				if (unshown && unmounting) end(unshown);
			}
		};
	}
</script>

<div class="agent-control">
	{#if refusal}
		<div class="refusal"><FailBanner text={words[refusalKeys[refusal]]} /></div>
	{/if}
	{#if drawn.length === 0}
		{#if !refusal}
			<p class="empty">{words[full ? 'agent.placeFull' : 'agent.empty']}</p>
		{/if}
	{:else}
		<ul>
			{#each drawn as row (row.key)}
				{@const outcome = row.state === 'ended' ? row.outcome : undefined}
				<li class="agent" use:outcomeTimer={{ key: row.key, outcome }}>
					<span class="identity">
						<AiMark />
						<span class="who">
							<span class="name">{row.name}</span
							>{#if row.state === 'here'}<TurnState outcome={row.turnState} {words} />{/if}
						</span>
					</span>
					{#if row.state === 'available' || (row.state === 'ended' && shown(row))}
						<button
							class="act"
							type="button"
							aria-label={words['agent.callLabel']({ name: row.name })}
							onclick={() => onCall(row.key)}
						>
							<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>{words['agent.call']}
						</button>
					{:else if row.state === 'ended'}
						{@const drawing = outcomeDrawings[row.outcome]}
						<span class="pending outcome" role="status">
							<svg viewBox="0 0 24 24" aria-hidden="true"><circle {...drawing.circle} /><path d={drawing.path} /></svg
							>{words[drawing.word]}
						</span>
					{:else if row.state === 'inviting'}
						<span class="pending" role="status">
							<WaitingDots />{words['agent.calling']}
						</span>
					{:else if onSendAway}
						{@const sendAway = onSendAway}
						<button
							class="act"
							type="button"
							aria-label={words['agent.askToLeaveLabel']({ name: row.name })}
							onclick={() => sendAway(row.key)}
						>
							<svg viewBox="0 0 24 24" aria-hidden="true"
								><path d="M14 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4M9 16l-4-4 4-4M5 12h10" /></svg
							>{words['agent.askToLeave']}
						</button>
					{/if}
				</li>
			{/each}
		</ul>
		{#if full && !refusal}
			<p class="empty">{words['agent.placeFull']}</p>
		{/if}
	{/if}
</div>

<style>
	.agent-control {
		padding-bottom: 4px;
		color: var(--text);
		font-family: var(--font-body);
		font-size: 14px;
	}
	ul {
		margin: 0;
		padding: 0;
		list-style-type: none;
	}
	.agent {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		box-sizing: border-box;
		gap: 0 10px;
		min-height: 40px;
		padding: 4px 8px 4px 14px;
	}
	.identity {
		display: flex;
		flex: 0 1 auto;
		align-items: center;
		gap: 10px;
		min-width: 0;
		max-width: 100%;
	}
	.identity > :global(.ai-mark) {
		color: var(--text-muted);
	}
	.who {
		display: flex;
		flex: 0 1 auto;
		flex-wrap: wrap;
		align-items: center;
		column-gap: 8px;
		min-width: 0;
	}
	.name {
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.act,
	.pending {
		margin-left: auto;
	}
	.act {
		position: relative;
		display: inline-flex;
		align-items: center;
		gap: 6px;
		min-height: 32px;
		padding: 0 12px 0 10px;
		border: 1px solid var(--border);
		border-radius: 999px;
		background: transparent;
		color: var(--text);
		font: inherit;
		font-size: 13px;
		font-weight: 600;
		white-space: nowrap;
		cursor: pointer;
	}
	.act svg {
		width: 15px;
		height: 15px;
		flex: none;
		fill: none;
		stroke: currentColor;
		stroke-width: 2;
		stroke-linecap: round;
		stroke-linejoin: round;
		color: var(--text-muted);
	}
	.act:hover {
		background: var(--surface-hover);
	}
	.act:focus-visible {
		outline: 2px solid currentColor;
		outline-offset: 2px;
	}
	.pending {
		display: inline-flex;
		align-items: center;
		gap: 8px;
		padding-right: 6px;
		color: var(--text-muted);
		font-size: 13px;
		white-space: nowrap;
	}
	.outcome {
		white-space: normal;
	}
	.pending svg {
		width: 15px;
		height: 15px;
		flex: none;
		fill: none;
		stroke: currentColor;
		stroke-width: 2;
		stroke-linecap: round;
		stroke-linejoin: round;
	}
	.refusal {
		margin: 6px 14px 4px;
	}
	.empty {
		margin: 0;
		padding: 10px 14px 12px;
		color: var(--text-muted);
		font-size: 13.5px;
		line-height: 1.4;
	}
	@media (any-pointer: coarse) {
		.agent {
			min-height: 44px;
		}
		.act::after {
			content: '';
			position: absolute;
			inset: -6px -2px;
		}
	}
</style>
