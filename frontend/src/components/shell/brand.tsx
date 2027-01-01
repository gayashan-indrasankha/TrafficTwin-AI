/** Two lanes: the solid one is the real road, the dashed one is its model. */
export function BrandMark({ className = "size-9" }: { className?: string }) {
  return (
    <svg viewBox="0 0 36 36" aria-hidden="true" className={className}>
      <rect width="36" height="36" rx="7" fill="#00674f" />
      <rect x="2.5" y="2.5" width="31" height="31" rx="5" fill="none" stroke="#fff" strokeWidth="1.5" />
      <path d="M9 11h18" stroke="#fff" strokeWidth="3.6" />
      <path d="M14 11v17" stroke="#fff" strokeWidth="3.6" />
      <path d="M22 13.6v14.4" stroke="#ffc629" strokeWidth="3.6" strokeDasharray="3.6 2.4" />
    </svg>
  );
}
