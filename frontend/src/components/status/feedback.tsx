import { AlertCircle, Inbox, LoaderCircle } from "lucide-react";

import { Button } from "@/components/ui/button";

export function LoadingState({ message = "Loading…" }: { message?: string }) {
  return (
    <div role="status" aria-live="polite" className="flex items-center gap-2 text-sm text-muted">
      <LoaderCircle aria-hidden="true" className="size-4 animate-spin" />
      {message}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-panel border border-danger bg-danger-soft px-4 py-3 text-sm font-medium">
      <AlertCircle aria-hidden="true" className="size-5 text-danger" />
      <span>{message}</span>
      {onRetry ? <Button type="button" variant="outline" onClick={onRetry}>Try again</Button> : null}
    </div>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="panel px-8 py-12 text-center">
      <Inbox aria-hidden="true" className="mx-auto mb-3 size-7 text-muted" />
      <h2 className="text-lg font-bold">{title}</h2>
      <p className="mx-auto mt-1 max-w-lg text-muted">{description}</p>
    </div>
  );
}
