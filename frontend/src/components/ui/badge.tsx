import * as React from "react";

import { cn } from "@/lib/utils";

function Badge({ className, ...props }: React.ComponentProps<"span">) {
  return (
    <span data-slot="badge"
      className={cn("inline-flex items-center gap-1.5 whitespace-nowrap rounded-[3px] px-1.5 py-0.5 align-middle text-xs font-semibold text-ink", className)}
      {...props} />
  );
}

export { Badge };
