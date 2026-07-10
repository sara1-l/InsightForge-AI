import { StatusChip } from "@/design-system";

const STATUS_MAP: Record<string, "pending" | "info" | "success" | "error"> = {
  pending: "pending",
  processing: "info",
  completed: "success",
  failed: "error",
};

export function DocumentStatusBadge({ status }: { status: string }) {
  const chipStatus = STATUS_MAP[status] ?? "pending";

  return (
    <StatusChip status={chipStatus} dot className="h-5 px-1.5 py-0 text-[0.65rem] capitalize">
      {status}
    </StatusChip>
  );
}
