import { cva, type VariantProps } from "class-variance-authority";
import { X } from "lucide-react";
import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

const chipVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition-all duration-150",
  {
    variants: {
      variant: {
        default: "border-border bg-card text-foreground hover:bg-secondary",
        secondary: "border-transparent bg-secondary text-secondary-foreground hover:bg-secondary/70",
        outline: "border-border bg-transparent text-muted-foreground hover:border-primary/40 hover:text-foreground",
        primary: "border-transparent bg-primary/10 text-primary hover:bg-primary/15",
        success: "border-transparent bg-success/10 text-success hover:bg-success/15",
        warning: "border-transparent bg-warning/10 text-warning hover:bg-warning/15",
        destructive: "border-transparent bg-destructive/10 text-destructive hover:bg-destructive/15",
        info: "border-transparent bg-info/10 text-info hover:bg-info/15",
      },
      selected: {
        true: "border-primary bg-primary text-white shadow-google",
        false: "",
      },
      disabled: {
        true: "pointer-events-none opacity-50",
        false: "",
      },
    },
    compoundVariants: [
      {
        selected: true,
        variant: "primary",
        className: "border-primary bg-primary text-white hover:bg-primary/90",
      },
    ],
    defaultVariants: {
      variant: "default",
    },
  },
);

interface ChipProps extends VariantProps<typeof chipVariants> {
  children: ReactNode;
  className?: string;
  icon?: ReactNode;
  onRemove?: () => void;
  removeLabel?: string;
  selected?: boolean;
  disabled?: boolean;
  onClick?: () => void;
}

export function Chip({
  children,
  className,
  icon,
  onRemove,
  removeLabel = "Remove",
  selected = false,
  disabled = false,
  onClick,
}: ChipProps) {
  const Tag = onClick ? "button" : "span";

  return (
    <Tag
      type={onClick ? "button" : undefined}
      onClick={onClick}
      className={cn(chipVariants({ variant: selected ? "primary" : undefined, selected, disabled }), className)}
      aria-pressed={onClick ? selected : undefined}
    >
      {icon}
      <span>{children}</span>
      {onRemove && (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onRemove();
          }}
          className="rounded-full p-0.5 opacity-60 transition-opacity hover:opacity-100"
          aria-label={`${removeLabel}: ${children}`}
        >
          <X className="size-3.5" />
        </button>
      )}
    </Tag>
  );
}

export { chipVariants };
