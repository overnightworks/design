import { mount, tick, unmount } from 'svelte';

const mounted: { target: HTMLElement; component: ReturnType<typeof mount> }[] = [];

/** Unmounts everything mounted so far and removes each mount target from the document. */
export async function unmountMounted(): Promise<void> {
	await Promise.all(
		mounted.splice(0).map(async ({ target, component }) => {
			await unmount(component);
			target.remove();
		})
	);
}

/** Mounts what `mountInto` mounts into a fresh element of the document, or into `place`. Call `unmountMounted` after each test. */
export async function mountInDocument(
	mountInto: (target: HTMLElement) => ReturnType<typeof mount>,
	place?: HTMLElement
): Promise<HTMLElement> {
	const target = place ?? document.createElement('div');
	if (!place) document.body.append(target);
	mounted.push({ target, component: mountInto(target) });
	await tick();
	return target;
}
