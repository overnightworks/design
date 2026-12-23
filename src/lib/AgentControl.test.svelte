<script lang="ts">
	import { untrack } from 'svelte';
	import AgentControl from './AgentControl.svelte';
	import type { AgentControlProps } from './types.ts';

	let { initial, control }: { initial: AgentControlProps['rows']; control: Omit<AgentControlProps, 'rows'> } = $props();

	// The app's rows are a signal, so the control's teardown reads them as an app's would be read.
	let rows = $state.raw(untrack(() => initial));
	let open = $state(true);

	export function setRows(next: AgentControlProps['rows']) {
		rows = next;
	}

	export function removeControlAndRows() {
		open = false;
		rows = [];
	}
</script>

{#if open}
	<AgentControl {...control} {rows} />
{/if}
