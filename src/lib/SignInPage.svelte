<script lang="ts">
	import FailBanner from './FailBanner.svelte';
	import LegalLinks from './LegalLinks.svelte';
	import type { SignInPageProps } from './types.ts';
	import WaitingDots from './WaitingDots.svelte';

	let { appName, state, legalLinks, legalLinksNewTab = false, words }: SignInPageProps = $props();

	/** A plain primary click starts the app's own sign-in; any modified or non-primary click keeps the browser's behaviour. */
	function startSignIn(event: MouseEvent, onSignIn: () => void): void {
		if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
		event.preventDefault();
		onSignIn();
	}
</script>

{#snippet banner({ text }: { text: string })}
	<div class="banner-slot"><FailBanner {text} /></div>
{/snippet}

{#snippet tabLink({ tabHref }: { tabHref: string })}
	<a class="plain-link" href={tabHref} target="_blank" rel="noopener">
		<svg viewBox="0 0 24 24" aria-hidden="true"
			><path d="M14 4h6v6M20 4l-8 8" /><path
				d="M19 13v6a1.5 1.5 0 0 1-1.5 1.5h-12A1.5 1.5 0 0 1 4 19V7a1.5 1.5 0 0 1 1.5-1.5H11"
			/></svg
		>{words['signIn.openInTab']}
	</a>
{/snippet}

<svelte:head>
	<!-- A template literal: Svelte's client compile guards a bare text expression against undefined, which a typed prop never is. -->
	<title>{`${appName}`}</title>
</svelte:head>

<div class="signin">
	<div class="grid-bg"></div>
	<div class="glow glow-primary"></div>
	<div class="glow glow-accent"></div>
	<main class="sign-in-card">
		<span class="wordmark" data-text={appName}>{appName}</span>
		{#if state.page === 'signed-out'}
			<h1>{words['signIn.loggedOut']}</h1>
			{#if state.unfinished}
				{@render banner({ text: words['signIn.signInUnfinished'] })}
			{/if}
			{@const onSignIn = state.onSignIn}
			<a
				class="sign-in-action primary"
				href={state.signInHref}
				data-sveltekit-reload
				onclick={onSignIn && ((event) => startSignIn(event, onSignIn))}>{words['signIn.logIn']}</a
			>
		{:else if state.page === 'signing-in'}
			<h1>{words['signIn.signingIn']}</h1>
			<p>{words['signIn.inOtherWindow']}</p>
			<div class="wait" aria-hidden="true">
				<svg viewBox="0 0 24 24"><rect x="3.5" y="5" width="17" height="14" rx="2" /><path d="M3.5 9.5h17" /></svg>
				<WaitingDots />
			</div>
			{@render tabLink({ tabHref: state.tabHref })}
		{:else if state.page === 'window-blocked'}
			<h1>{words['signIn.windowBlocked']}</h1>
			<p>{words['signIn.windowBlockedSentence']}</p>
			{@render tabLink({ tabHref: state.tabHref })}
		{:else if state.page === 'login-failed'}
			<h1>{words['signIn.loginFailed']}</h1>
			{@render banner({ text: words['signIn.loginFailedBanner'] })}
			<a class="sign-in-action primary" href={state.signInHref} data-sveltekit-reload>{words['signIn.tryAgain']}</a>
		{:else}
			<h1>{words['signIn.noAccess']}</h1>
			<p>{words['signIn.noAccessSentence']({ appName })}</p>
			{#if state.logOutAction !== undefined}
				<form class="log-out" method="post" action={state.logOutAction}>
					<button class="sign-in-action secondary" type="submit">{words['signIn.logOut']}</button>
				</form>
			{:else if state.onLogOut !== undefined}
				{#if state.logOutFailure}
					<p role="alert">{state.logOutFailure}</p>
				{/if}
				<button class="sign-in-action secondary" type="button" onclick={state.onLogOut}>{words['signIn.logOut']}</button>
			{/if}
		{/if}
	</main>
	<LegalLinks links={legalLinks} {words} newTab={legalLinksNewTab} />
</div>

<style>
	.signin {
		--glow-mix: 4%;
		--glow: color-mix(in srgb, var(--primary) var(--glow-mix), transparent);
		position: relative;
		overflow: hidden;
		min-height: 100dvh;
		box-sizing: border-box;
		padding: 36px 16px 24px;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 18px;
		background: var(--bg-deep);
		color: var(--text);
		font-family: var(--font-body);
	}
	:global(:root[data-theme='dark']) .signin {
		--glow-mix: 3%;
	}
	@media (prefers-color-scheme: dark) {
		:global(:root:not([data-theme='light'])) .signin {
			--glow-mix: 3%;
		}
	}
	.grid-bg {
		position: absolute;
		inset: 0;
		/* The lines are a mask over a plain colour, not a background image: a contrast check cannot read through an image. */
		background: var(--glow);
		mask-image:
			linear-gradient(#000 1px, transparent 1px),
			linear-gradient(90deg, #000 1px, transparent 1px);
		mask-size: 40px 40px;
	}
	/* Each glow fills the page and is a mask over a plain colour, a blurred disc past the corner: an element past the page's edge would widen its scroll width. */
	.glow {
		position: absolute;
		inset: 0;
		opacity: 0.15;
		pointer-events: none;
	}
	.glow-primary {
		background: var(--primary);
		mask-image: radial-gradient(
			circle 300px at calc(100% - 60px) 60px,
			rgb(0 0 0 / 0.9),
			rgb(0 0 0 / 0.81) 60px,
			rgb(0 0 0 / 0.56) 120px,
			rgb(0 0 0 / 0.4) 150px,
			rgb(0 0 0 / 0.26) 180px,
			rgb(0 0 0 / 0.14) 210px,
			rgb(0 0 0 / 0.07) 240px,
			rgb(0 0 0 / 0.03) 270px,
			transparent
		);
	}
	.glow-accent {
		background: var(--accent);
		mask-image: radial-gradient(
			circle 270px at 60px calc(100% - 60px),
			rgb(0 0 0 / 0.77),
			rgb(0 0 0 / 0.65) 60px,
			rgb(0 0 0 / 0.38) 120px,
			rgb(0 0 0 / 0.24) 150px,
			rgb(0 0 0 / 0.13) 180px,
			rgb(0 0 0 / 0.065) 210px,
			rgb(0 0 0 / 0.027) 240px,
			transparent
		);
	}
	.sign-in-card {
		position: relative;
		z-index: 1;
		width: 340px;
		max-width: 100%;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 16px;
		text-align: center;
	}
	.sign-in-action {
		width: 100%;
		white-space: nowrap;
	}
	.wordmark {
		position: relative;
		display: inline-block;
		font-family: var(--font-display);
		font-size: 27px;
		letter-spacing: 0.14em;
		text-transform: uppercase;
		color: var(--text);
		line-height: 1.1;
		overflow-wrap: anywhere;
	}
	.wordmark::before,
	.wordmark::after {
		content: attr(data-text);
		content: attr(data-text) / '';
		position: absolute;
		inset: 0;
		pointer-events: none;
		opacity: 0.85;
	}
	.wordmark::before {
		color: var(--primary);
		clip-path: inset(0 0 65% 0);
	}
	.wordmark::after {
		color: var(--accent);
		clip-path: inset(65% 0 0 0);
	}
	h1 {
		margin: 0;
		font-family: var(--font-display);
		font-weight: 400;
		font-size: 18px;
		letter-spacing: 0.03em;
		overflow-wrap: anywhere;
	}
	p {
		margin: 0;
		font-size: 14px;
		color: var(--text-muted);
	}
	.banner-slot {
		width: 100%;
	}
	.wait {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 8px;
		height: 44px;
		color: var(--text-muted);
	}
	.wait svg {
		width: 24px;
		height: 24px;
	}
	svg {
		flex: none;
		fill: none;
		stroke: currentColor;
		stroke-width: 2;
		stroke-linecap: round;
		stroke-linejoin: round;
	}
	.plain-link {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		font-size: 14px;
		color: var(--text);
		text-decoration: none;
		border-bottom: 1px solid var(--text-muted);
	}
	.plain-link svg {
		width: 14px;
		height: 14px;
	}
	.plain-link:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 2px;
	}
	.log-out {
		display: contents;
	}
</style>
