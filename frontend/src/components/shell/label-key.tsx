import { dataLabels } from "@/components/status/data-label-badge";

/** The five data labels. Every number in the app has one of them. */
export function LabelKey() {
  return (
    <section aria-label="Data labels" className="mt-auto border-t border-white/12 px-3 pt-5 text-[0.8125rem] text-[#b4c2be]">
      <h2 className="font-semibold text-[#e3eae8]">Where a number comes from</h2>
      <dl className="mt-2.5 space-y-1.5">
        {dataLabels.map(({ id, text, meaning, onDark }) => (
          <div key={id} className="flex items-baseline gap-2">
            <span aria-hidden="true" className="size-2 shrink-0 rounded-[1px]" style={{ background: onDark }} />
            <dt className="sr-only">{text}</dt><dd><span aria-hidden="true" className="font-semibold text-[#e3eae8]">{text}</span> {meaning}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
