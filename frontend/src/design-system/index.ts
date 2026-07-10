/**
 * InsightForge AI Design System
 *
 * Canonical tokens, theme, and reusable UI primitives.
 * Import from `@/design-system` for new work; legacy `@/components/ui/*` re-exports remain for existing pages.
 */

// Tokens
export * from "./tokens";

// Components
export { Badge, badgeVariants, type BadgeProps } from "./components/Badge";
export { Button, buttonVariants, type ButtonProps } from "./components/Button";
export {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  CardFooter,
  CardIcon,
  type CardProps,
} from "./components/Card";
export { EmptyState, type EmptyStateProps } from "./components/EmptyState";
export {
  Dropdown,
  DropdownTrigger,
  DropdownGroup,
  DropdownPortal,
  DropdownContent,
  DropdownItem,
  DropdownLabel,
  DropdownSeparator,
  type DropdownContentProps,
  type DropdownItemProps,
} from "./components/Dropdown";
export { Icon, type IconProps } from "./components/Icon";
export { Input, type InputProps } from "./components/Input";
export { MiniBarChart, MiniProgressRing, type MiniChartProps } from "./components/MiniChart";
export { Modal, type ModalProps } from "./components/Modal";
export { PageHeader, type PageHeaderProps } from "./components/PageHeader";
export { SearchBar, type SearchBarProps } from "./components/SearchBar";
export { SectionTitle, type SectionTitleProps } from "./components/SectionTitle";
export { Sidebar, isItemActive, type SidebarProps, type SidebarNavItem } from "./components/Sidebar";
export { Skeleton, type SkeletonProps } from "./components/Skeleton";
export {
  PageLoadingSkeleton,
  CardGridSkeleton,
  type PageLoadingSkeletonProps,
} from "./components/PageLoadingSkeleton";
export { StatCard, type StatCardProps } from "./components/StatCard";
export { StatusChip, type StatusChipProps } from "./components/StatusChip";
export { Tag, type TagProps } from "./components/Tag";
export { TopNavbar, type TopNavbarProps } from "./components/TopNavbar";
export {
  Tooltip,
  TooltipTrigger,
  TooltipContent,
  TooltipProvider,
  type TooltipContentProps,
} from "./components/Tooltip";

// Motion
export {
  MotionProvider,
  PageTransition,
  LoadingIndicator,
  LoadingSpinner,
  StaggerList,
  StaggerItem,
  useReducedMotion,
} from "./motion";
