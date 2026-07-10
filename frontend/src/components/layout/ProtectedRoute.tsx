import { Navigate, Outlet, useLocation } from "react-router-dom";
import { Skeleton } from "@/design-system";
import { useAuth } from "@/features/auth/AuthProvider";

export function ProtectedRoute() {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-background px-4">
        <Skeleton className="h-10 w-10 rounded-[var(--radius-md)]" />
        <Skeleton className="h-4 w-32" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  return <Outlet />;
}
