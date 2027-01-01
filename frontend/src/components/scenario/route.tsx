import { cn } from "@/lib/utils";

const nodes = [["S", 60, 92], ["A", 200, 92], ["B", 520, 92], ["T", 660, 92], ["C", 200, 262], ["D", 520, 262]] as const;
const direct = "M60 92H660";
const detour = "M60 92H200V262H520V92H660";
const cars = ["#ffd24d", "#f3f6f5", "#7fb4f5", "#f3f6f5", "#f0894d"];

function Asphalt({ d }: { d: string }) {
  return (
    <g fill="none" strokeLinejoin="round">
      <path d={d} stroke="#3a4844" strokeWidth="38" />
      <path d={d} stroke="#dfe7e4" strokeWidth="32" />
      <path d={d} stroke="#3a4844" strokeWidth="29" />
      <path d={d} stroke="#9fb0aa" strokeWidth="1.8" strokeDasharray="11 10" />
    </g>
  );
}

/** The six-node road, seen from above. The moving cars only show the route. They are not simulated traffic. */
export function Road({ closed, onToggle, compact = false }: { closed: boolean; onToggle?: () => void; compact?: boolean }) {
  const route = closed ? detour : direct;
  return (
    <figure className="flex h-full flex-col overflow-hidden rounded-panel border border-[#2c3a36] bg-[#1b2825] text-white">
      {compact ? null : (
        <figcaption className="flex flex-wrap items-center justify-between gap-2 border-b border-[#2c3a36] px-5 py-3">
          <span className="font-bold">Route preview</span>
          <span className={cn("rounded-[3px] px-2 py-0.5 text-sm font-bold", closed ? "bg-[#e8702c] text-[#1b1008]" : "bg-[#0c7a5f]")}>
            {closed ? "A–B closed" : "All roads open"}
          </span>
        </figcaption>
      )}
      <div className={cn("flex flex-1 items-center justify-center", compact ? "px-3 py-4" : "px-3 py-6 sm:px-8")}>
        <svg viewBox={compact ? "30 22 660 306" : "0 0 720 330"} className={compact ? "w-full max-w-md" : "w-full max-w-[52rem]"} role="img"
          aria-label={closed ? "Detour from S via A, C, D and B to T" : "Direct route from S via A and B to T"}>
          <defs>
            <pattern id="barrier" width="18" height="18" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="18" height="18" fill="#f4f1ea" /><rect width="9" height="18" fill="#e8702c" />
            </pattern>
          </defs>
          <Asphalt d="M200 92V262H520V92" />
          <Asphalt d={direct} />
          <path d={route} fill="none" stroke="#35c795" strokeWidth="5" strokeOpacity="0.9" strokeLinejoin="round" />
          {cars.map((color, index) => (
            <g key={`${closed} ${color} ${index}`} className="vehicle" aria-hidden="true"
              style={{ offsetPath: `path("${route}")`, "--trip": closed ? "15s" : "9s", "--rest": `${10 + index * 19}%`, animationDelay: `${-index * (closed ? 3 : 1.8)}s` } as React.CSSProperties}>
              <rect x="-13" y="-7" width="26" height="14" rx="4" fill={color} /><rect x="1" y="-5" width="6" height="10" rx="1.5" fill="#1b2825" /><rect x="-10" y="-5" width="4" height="10" rx="1.500" fill="#1b2825" opacity="0.7" />
            </g>
          ))}
          {closed ? (
            <g>
              <rect x="232" y="76" width="18" height="32" rx="2" fill="url(#barrier)" /><rect x="470" y="76" width="18" height="32" rx="2" fill="url(#barrier)" />
              <rect x="296" y="72" width="128" height="40" rx="4" fill="#e8702c" /><rect x="299.5" y="75.500" width="121" height="33" rx="2.500" fill="none" stroke="#1b1008" strokeWidth="1.800" />
              <text x="360" y="99" textAnchor="middle" fontSize="18" fontWeight="800" fill="#1b1008">Road closed</text>
            </g>
          ) : null}
          <g textAnchor="middle" fontSize={compact ? 25 : 17} fontWeight="600" fill="#c3d0cc">
            {compact ? null : <><text x="60" y="48">Start</text><text x="660" y="48">End</text></>}
            <text x="360" y="52">Direct · 500 m</text>
            <text x="360" y={compact ? 314 : 306}>Detour · 1,100 m</text>
          </g>
          {nodes.map(([id, x, y]) => (
            <g key={id}>
              <circle cx={x} cy={y} r="20" fill={id === "S" || id === "T" ? "#00674f" : "#1b2825"} stroke="#fff" strokeWidth="3" />
              <text x={x} y={y + 6.5} fontSize="18" fontWeight="800" textAnchor="middle" fill="#fff">{id}</text>
            </g>
          ))}
          {onToggle ? <rect x="222" y="66" width="276" height="52" fill="transparent" className="cursor-pointer" onClick={onToggle}><title>{closed ? "Open road A–B" : "Close road A–B"}</title></rect> : null}
        </svg>
      </div>
      {compact ? null : (
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 border-t border-[#2c3a36] px-5 py-3 text-sm">
          <span className="font-bold text-[#6fe0b8]">{closed ? "S → A → C → D → B → T" : "S → A → B → T"}</span>
          <span className="text-[#c3d0cc]"><span>{closed ? "2.1" : "1.5"} km · schematic</span>. The cars show the route, not simulated traffic.</span>
        </div>
      )}
    </figure>
  );
}
