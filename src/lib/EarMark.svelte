<script lang="ts">
	import { earPaths, strikePath } from './glyphs.js';
	import type { EarMarkProps } from './types.ts';

	let { agent, person, notHearingReason, compact = false, words }: EarMarkProps = $props();

	const notHearing = $derived(notHearingReason !== undefined);
	const name = $derived(
		notHearingReason === undefined
			? person === undefined
				? words['hearing.agentHearsYou']({ agent })
				: words['hearing.agentHearsPerson']({ agent, name: person })
			: person === undefined
				? words['hearing.agentNotHearingYou']({ agent, reason: notHearingReason })
				: words['hearing.agentNotHearingPerson']({ agent, name: person, reason: notHearingReason })
	);
</script>

<span class="ear-mark" role="img" aria-label={name} title={name}>
	<span class="disc" class:not-hearing={notHearing}>
		<svg viewBox="0 0 24 24" aria-hidden="true">
			{#each earPaths as path (path)}<path d={path} />{/each}
			{#if notHearing}<path d={strikePath} />{/if}
		</svg>
	</span>
	{#if !compact}
		<span class="pill" class:with-reason={notHearing}
			>{#if notHearing}<span class="line">{agent}</span>{' '}<span class="line reason">{notHearingReason}</span
				>{:else}{agent}{/if}</span
		>
	{/if}
</span>

<style>
	.ear-mark {
		display: flex;
		align-items: flex-start;
		gap: 6px;
		width: fit-content;
		max-width: 100%;
	}
	.disc,
	.pill {
		background: var(--glass-dark);
		/* The standard property comes last: lightningcss keeps only the last of the pair. */
		-webkit-backdrop-filter: blur(12px);
		backdrop-filter: blur(12px);
	}
	.disc {
		display: grid;
		place-items: center;
		flex: none;
		width: 30px;
		height: 30px;
		border-radius: 50%;
		color: var(--accent);
		box-shadow: inset 0 0 0 1.5px var(--accent);
	}
	.disc.not-hearing {
		color: var(--on-stage-soft);
		box-shadow: none;
	}
	.disc svg {
		width: 18px;
		height: 18px;
		fill: none;
		stroke: currentColor;
		stroke-width: 2;
		stroke-linecap: round;
		stroke-linejoin: round;
	}
	.pill {
		min-width: 0;
		overflow: hidden;
		/* Centres the pill's first line on the 30 px disc, whatever number of lines the pill has. */
		margin-top: 4px;
		padding: 0 10px;
		/* Half the one-line height, so a pill of any number of lines keeps the same corners. */
		border-radius: 11px;
		color: var(--on-stage);
		font-family: var(--font-body);
		font-size: 12.5px;
		font-weight: 600;
		line-height: 22px;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	/* A not hearing pill breaks between the name and the reason only where they do not fit one line. The name then
	   ends in an ellipsis only where it alone is wider than the pill; the reason wraps over as many lines as it needs. */
	.pill.with-reason {
		white-space: normal;
	}
	.line {
		display: inline-block;
		vertical-align: top;
		max-width: 100%;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.reason {
		overflow: visible;
		overflow-wrap: anywhere;
		text-overflow: clip;
		white-space: normal;
		color: var(--on-stage-soft);
		font-weight: 400;
	}
</style>
