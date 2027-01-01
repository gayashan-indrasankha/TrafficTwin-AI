import { cn } from "@/lib/utils";

/** Two or three views of the same page. */
export function Segmented<T extends string>({ name, options, value, onChange }: {
  name: string; options: readonly { id: T; text: string }[]; value: T; onChange: (value: T) => void;
}) {
  return (
    <nav aria-label={name} className="inline-flex rounded-control border border-line-strong bg-surface p-[3px]">
      {options.map((option) => (
        <button key={option.id} type="button" aria-pressed={value === option.id} onClick={() => onChange(option.id)}
          className={cn("h-8 rounded-[2px] px-4 text-sm font-semibold transition-colors",
            value === option.id ? "bg-brand text-white hover:bg-brand-hover" : "text-muted hover:bg-sunken hover:text-ink")}>
          {option.text}
        </button>
      ))}
    </nav>
  );
}
