<script lang="ts">
	import { earPaths, eyePaths, strikePath } from './glyphs.js';
	import type { EarMarkProps } from './types.js';
	import type { Words as KitWords } from './words/de.js';

	type EarMarkKind = NonNullable<EarMarkProps['kind']>;

	const nameKeys = {
		hear: { own: 'hearing.agentHearsYou', other: 'hearing.agentHearsPerson' },
		see: { own: 'hearing.agentMaySeeYou', other: 'hearing.agentMaySeePerson' },
		hearAndSee: { own: 'hearing.agentHearsAndMaySeeYou', other: 'hearing.agentHearsAndMaySeePerson' }
	} satisfies Record<EarMarkKind, { own: keyof KitWords; other: keyof KitWords }>;
	const notHearingNameKeys = {
		hear: { own: 'hearing.agentNotHearingYou', other: 'hearing.agentNotHearingPerson' },
		hearAndSee: { own: 'hearing.agentMaySeeNotHearingYou', other: 'hearing.agentMaySeeNotHearingPerson' }
	} satisfies Record<Exclude<EarMarkKind, 'see'>, { own: keyof KitWords; other: keyof KitWords }>;

	let { agent, person, kind = 'hear', notHearingReason, compact = false, words }: EarMarkProps = $props();

	const notHearing = $derived(notHearingReason !== undefined);
	const name = $derived.by(() => {
		if (kind !== 'see' && notHearingReason !== undefined) {
			const keys = notHearingNameKeys[kind];
			return person === undefined
				? words[keys.own]({ agent, reason: notHearingReason })
				: words[keys.other]({ agent, name: person, reason: notHearingReason });
		}
		const keys = nameKeys[kind];
		return person === undefined ? words[keys.own]({ agent }) : words[keys.other]({ agent, name: person });
	});
</script>

<span class="ear-mark" role="img" aria-label={name} title={name}>
	<span class="disc" class:capsule={kind === 'hearAndSee'} class:not-hearing={notHearing}>
		{#if kind !== 'see'}
			<svg class="ear" viewBox="0 0 24 24" aria-hidden="true">
				{#each earPaths as path (path)}<path d={path} />{/each}
				{#if notHearing}<path d={strikePath} />{/if}
			</svg>
		{/if}
		{#if kind !== 'hear'}
			<svg class="eye" viewBox="0 0 24 24" aria-hidden="true">
				{#each eyePaths as path (path)}<path d={path} />{/each}
			</svg>
		{/if}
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
	.capsule {
		align-content: center;
		gap: 6px;
		height: 52px;
		border-radius: 15px;
	}
	.disc.not-hearing:not(.capsule) {
		color: var(--on-stage-soft);
		box-shadow: none;
	}
	/* The capsule may still see: only its ear goes soft. */
	.capsule.not-hearing .ear {
		color: var(--on-stage-soft);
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
	/* Without a reason the name stands centred on the capsule; a reason's pill starts at its top, beside the ear. */
	.capsule + .pill:not(.with-reason) {
		margin-top: 15px;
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
