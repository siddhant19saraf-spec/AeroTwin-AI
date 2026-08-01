import { cva, type VariantProps } from "class-variance-authority";
import { AlertCircle, AlertTriangle, CheckCircle2, Info, X } from "lucide-react";
import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

const alertVariants = cva(
  "relative flex w-full items-start gap-3 rounded-2xl border p-4 text-sm transition-all",
  {
    variants: {
      variant: {
        default: "border-primary/20 bg-primary/5 text-foreground",
        info: "border-info/20 bg-info/5 text-foreground",
        success: "border-success/25 bg-success/10 text-foreground",
        warning: "border-warning/30 bg-warning/10 text-foreground",
        destructive: "border-destructive/25 bg-destructive/10 text-foreground",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  },
);

const iconMap = {
  default: Info,
  info: Info,
  success: CheckCircle2,
  warning: AlertTriangle,
  destructive: AlertCircle,
} as const;

const iconColorMap = {
  default: "text-primary",
  info: "text-info",
  success: "text-success",
  warning: "text-warning",
  destructive: "text-destructive",
} as const;

interface AlertProps extends VariantProps<typeof alertVariants> {
  title?: string;
  children?: ReactNode;
  className?: string;
  icon?: ReactNode;
  onDismiss?: () => void;
  role?: "alert" | "status";
}

export function Alert({
  variant = "default",
  title,
  children,
  className,
  icon,
  onDismiss,
  role,
}: AlertProps) {
  const DefaultIcon = iconMap[variant ?? "default"];

  return (
    <div
      role={role ?? (variant === "destructive" ? "alert" : "status")}
      className={cn(alertVariants({ variant }), className)}
    >
      <div className={cn("mt-0.5 shrink-0", iconColorMap[variant ?? "default"])}>
        {icon ?? <DefaultIcon className="size-[18px]" />}
      </div>
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold leading-snug text-foreground">{title}</p>}
        {children && (
          <div className={cn("leading-relaxed text-muted-foreground", title && "mt-1")}>
            {children}
          </div>
        )}
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="shrink-0 rounded-lg p-1 text-muted-foreground/70 transition-colors hover:bg-foreground/5 hover:text-foreground"
          aria-label="Dismiss alert"
        >
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
}

export { alertVariants };
