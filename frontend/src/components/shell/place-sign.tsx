import { places, type PlaceId } from "@/lib/places";
import { cn } from "@/lib/utils";

/** California state routes use a shield in the shape of a miner's spade. */
function RouteShield({ number }: { number: string }) {
  return (
    <svg viewBox="0 0 32 34" aria-hidden="true" className="h-8 w-7 shrink-0">
      <path d="M16 1.5c4 3.2 9.6 7 12.4 12.2 2.6 5-.3 11.3-5.600 14.500C19.800 30 17.600 31.300 16 33c-1.600-1.700-3.800-3-6.800-4.800C3.900 25 1 18.700 3.600 13.700 6.400 8.500 12 4.700 16 1.500Z" fill="#00513e" stroke="#fff" strokeWidth="1.800" />
      <text x="16" y="23.500" textAnchor="middle" fontSize="13" fontWeight="800" fill="#fff">{number}</text>
    </svg>
  );
}

/** Says which place the numbers on the page belong to. */
export function PlaceSign({ place, className }: { place: PlaceId; className?: string }) {
  const { name, region, color, route } = places[place];
  return (
    <p className={cn("sign inline-flex items-center gap-2.5 px-4 py-2 leading-tight", className)} style={{ "--sign": color } as React.CSSProperties}>
      {route ? <RouteShield number={route} /> : null}
      <span><span className="block text-[0.9375rem] font-bold">{name}</span><span className="block text-xs font-medium">{region}</span></span>
    </p>
  );
}
