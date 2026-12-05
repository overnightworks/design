<script lang="ts">
	// Language-invariant label kept out of ./words/de.js so importing AiMark never pulls the German catalog into the entry chunk; AiMark.test.ts pins it equal to words['aiMark.label'] across every language.
	const label = 'AI';
</script>

<span class="ai-mark">{label}</span>

<style>
	.ai-mark {
		display: inline-flex;
		align-items: center;
		flex: none;
		padding: 0 5px;
		border: 1.5px solid currentColor;
		border-radius: 999px;
		font-size: 0.6rem;
		font-weight: 750;
		letter-spacing: 0.04em;
		line-height: 1.5;
	}
</style>
