import { Route } from "lucide-react";

const nodes = [
  ["S", 36, 74],
  ["A", 146, 74],
  ["B", 414, 74],
  ["T", 524, 74],
  ["C", 146, 204],
  ["D", 414, 204],
] as const;

export function Road({ closed }: { closed: boolean }) {
  const active = "#087b78",
    idle = "#adbfcb";
  const direct = closed ? "#ba473b" : active;
  const bypass = closed ? active : idle;
  return (
    <figure className="flex h-full flex-col overflow-hidden rounded-xl border border-[#dae6e9] bg-[#f5fafb]">
      <figcaption className="flex flex-wrap items-center justify-between gap-2 border-b border-[#dae6e9] bg-white px-5 py-4 text-sm">
        <span className="flex items-center gap-2 font-semibold">
          <Route size={17} className="text-teal-700" />
          Route preview
        </span>
        <span className={closed ? "text-rose-800" : "text-teal-800"}>
          {closed ? "A–B closed" : "All roads open"}
        </span>
      </figcaption>
      <div
        className="flex flex-1 items-center justify-center px-2 py-5 sm:px-5"
        style={{
          backgroundImage: "radial-gradient(#d7e4e7 0.85px, transparent 0.85px)",
          backgroundSize: "14px 14px",
        }}
      >
        <svg
          viewBox="0 0 560 254"
          className="w-full max-w-[720px]"
          role="img"
          aria-label={
            closed ? "Detour from S via A, C, D and B to T" : "Direct route from S via A and B to T"
          }
        >
          <g fill="none" strokeWidth="9" strokeLinejoin="round">
            <path d="M146 74V204H414V74" stroke={bypass} />
            <path d="M36 74H146M414 74H524" stroke={active} />
            <path d="M146 74H414" stroke={direct} strokeDasharray={closed ? "10 8" : undefined} />
          </g>
          <g fill="none" stroke="white" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round">
            <path d="M86 71l4 3-4 3M466 71l4 3-4 3M276 201l4 3-4 3M143 139l3 4 3-4M411 143l3-4 3 4" />
            {!closed && <path d="M276 71l4 3-4 3" />}
          </g>
          {closed && (
            <g>
              <circle cx="280" cy="74" r="13" fill={direct} />
              <path d="M274 74h12" stroke="white" strokeWidth="4" />
            </g>
          )}
          <g textAnchor="middle" fontSize="16" fontWeight="500" fill="#456074">
            <text x="36" y="37">
              Start
            </text>
            <text x="524" y="37">
              End
            </text>
            <text x="280" y="40" fill={direct}>
              {closed ? "Road closed" : "Direct · 500 m"}
            </text>
            <text x="280" y="180" fill={closed ? active : "#456074"}>
              Detour · 1,100 m
            </text>
          </g>
          {nodes.map(([id, x, y]) => {
            const end = id === "S" || id === "T";
            return (
              <g key={id}>
                <circle
                  cx={x}
                  cy={y}
                  r="19"
                  fill={end ? "#163c51" : "white"}
                  stroke={end ? "#163c51" : y === 204 ? bypass : active}
                  strokeWidth="3"
                />
                <text
                  x={x}
                  y={y + 6}
                  fontSize="18"
                  fontWeight="600"
                  textAnchor="middle"
                  fill={end ? "white" : "#163c51"}
                >
                  {id}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#dae6e9] bg-white px-5 py-4 text-sm">
        <span className="font-medium text-teal-800">
          {closed ? "S → A → C → D → B → T" : "S → A → B → T"}
        </span>
        <span className="text-slate-600">{closed ? "2.1" : "1.5"} km · schematic</span>
      </div>
    </figure>
  );
}
