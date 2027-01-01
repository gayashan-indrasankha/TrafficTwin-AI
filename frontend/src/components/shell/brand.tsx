/** A road and its digital twin: the solid lane is the real road, the dashed lane beside it is the model.
 *  The browser-tab icon `src/app/icon.svg` has the same drawing. Change both together. */
export function BrandMark({ className = "size-9" }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 48" fill="none" aria-hidden="true" className={className}>
      <rect width="48" height="48" rx="10" fill="#00674f" />
      <path d="M12.13 40.5V37.02A22.8 22.8 0 0 1 20.27 19.56A11.2 11.2 0 0 0 24.27 10.98V7.5" stroke="#fff" strokeWidth="7.8" />
      <path d="M23.73 40.5V37.02A11.2 11.2 0 0 1 27.73 28.44A22.8 22.8 0 0 0 35.87 10.98V7.5" stroke="#ffc629" strokeWidth="7.8" strokeDasharray="9.54 4" />
    </svg>
  );
}
