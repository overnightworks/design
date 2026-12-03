<script lang="ts">
	import { words } from './words/de.js';
	// No props: the text is the same in every language, so the source words module holds it for all of them.
</script>

<span class="ai-mark">{words['aiMark.label']}</span>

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
