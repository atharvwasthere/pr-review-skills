---
id: fe-popover-portal-focus
title: Popovers, dialogs and menus - portals, focus traps and asChild
floor: false
severity_default: Should fix
signals:
  - 'Primitive\.Content'
  - '\basChild\b'
  - 'modal=\{false\}'
  - '(Dialog|Popover|DropdownMenu|Tooltip|Select)Content'
  - 'Portal'
  - 'onPointerDownOutside|onInteractOutside|onOpenChange'
---

## Mechanism
Headless overlay primitives such as Radix have contracts that are easy to break in a diff.
- Floating content rendered without a portal is clipped by an `overflow` ancestor or a transformed grid row.
- `asChild` merges props and a ref into the child. A custom child that does not forward the ref or spread props loses positioning and handlers.
- A dialog without a title fails accessibility checks and screen readers announce nothing.
- Two modal layers from different libraries, or nested modal layers, fight over focus and body pointer events. Closing one can leave the page unclickable.
- Outside-click and open-change callbacks fire in cases the author did not expect (a click inside a nested portal counts as outside).

When the diff relies on one of these callbacks or events, read the installed library source for its exact behaviour.
Do not reason from the name.

## Diff signal
- Raw primitive content with no portal wrapper.
- `asChild` around a custom component with no `forwardRef` or `{...props}`.
- A dialog with no title element.
- A modal opened from inside another modal, especially across UI libraries.
- `modal={false}` added to silence a focus problem.

## False-positive trap
- Shared wrappers that already portal. The overlay lists them.
- `asChild` on a native element or a component known to forward refs.

## Severity
Should fix. Bug when the page becomes unclickable or a confirm button cannot be reached.

## Fix pattern
- Use the shared wrapper, or wrap content in the primitive's portal.
- Make `asChild` children forward the ref and spread props.
- Give every dialog a title (visually hidden if needed).
- Avoid stacking modal layers from different libraries; close one before opening the other.

## Example
```tsx
// Before: the trigger loses its ref, so the menu opens at the top-left corner.
const IconTrigger = ({ icon }: { icon: ReactNode }) => <span className="p-1">{icon}</span>;
<DropdownMenu.Trigger asChild><IconTrigger icon={<MoreIcon />} /></DropdownMenu.Trigger>

// After
const IconTrigger = forwardRef<HTMLButtonElement, IconTriggerProps>(({ icon, ...props }, ref) => (
  <button ref={ref} type="button" aria-label="More actions" {...props}>{icon}</button>
));
```
