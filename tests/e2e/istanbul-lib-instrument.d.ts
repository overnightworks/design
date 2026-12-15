// The library ships no types; vite-plugin-istanbul's CustomInstrumenter is the contract this harness uses it through.
declare module 'istanbul-lib-instrument' {
	import type { CustomInstrumenter } from 'vite-plugin-istanbul';

	export function createInstrumenter(options: Record<string, unknown>): CustomInstrumenter;
}
