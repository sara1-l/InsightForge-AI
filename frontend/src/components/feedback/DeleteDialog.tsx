import { ConfirmationDialog } from "./ConfirmationDialog";

export interface DeleteDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  /** Entity name shown in the description, e.g. document title */
  itemName?: string;
  title?: string;
  description?: string;
  onConfirm: () => void | Promise<void>;
  loading?: boolean;
}

export function DeleteDialog({
  open,
  onOpenChange,
  itemName,
  title = "Delete",
  description,
  onConfirm,
  loading = false,
}: DeleteDialogProps) {
  const resolvedDescription =
    description ??
    (itemName
      ? `Are you sure you want to delete “${itemName}”? This action cannot be undone.`
      : "Are you sure you want to delete this item? This action cannot be undone.");

  return (
    <ConfirmationDialog
      open={open}
      onOpenChange={onOpenChange}
      title={title}
      description={resolvedDescription}
      confirmLabel="Delete"
      cancelLabel="Cancel"
      destructive
      loading={loading}
      onConfirm={onConfirm}
    />
  );
}
