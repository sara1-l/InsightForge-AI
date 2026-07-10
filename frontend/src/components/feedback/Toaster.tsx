import {
  Toast,
  ToastClose,
  ToastDescription,
  ToastProvider,
  ToastTitle,
  ToastViewport,
  toastIcons,
} from "@/components/ui/toast";
import { useToast } from "./use-toast";

export function Toaster() {
  const { toasts } = useToast();

  return (
    <ToastProvider swipeDirection="right" duration={4000}>
      {toasts.map(function ({ id, title, description, action, variant = "default", ...props }) {
        const Icon = toastIcons[variant] ?? toastIcons.default;
        const iconClass =
          variant === "success"
            ? "text-success"
            : variant === "error"
              ? "text-destructive"
              : variant === "warning"
                ? "text-warning"
                : variant === "info"
                  ? "text-info"
                  : "text-muted-foreground";

        return (
          <Toast key={id} variant={variant} {...props}>
            <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${iconClass}`} aria-hidden />
            <div className="grid flex-1 gap-1 pr-6">
              {title && <ToastTitle>{title}</ToastTitle>}
              {description && <ToastDescription>{description}</ToastDescription>}
            </div>
            {action}
            <ToastClose />
          </Toast>
        );
      })}
      <ToastViewport />
    </ToastProvider>
  );
}
