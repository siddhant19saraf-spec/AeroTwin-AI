import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description?: string;
  action?: {
    label: string;
    onClick: () => void;
  };
  className?: string;
  variant?: "default" | "glass";
}

export function EmptyState({ icon, title, description, action, className, variant = "default" }: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center gap-4 py-16 animate-fade-in",
        variant === "glass" && "glass-card",
        className,
      )}
    >
      {icon && (
        <div className="flex h-12 w-12 items-center justify-center rounded-full bg-muted text-muted-foreground animate-scale-in">
          {icon}
        </div>
      )}
      <div className="text-center">
        <h3 className="text-lg font-semibold">{title}</h3>
        {description && <p className="mt-1 max-w-sm text-sm text-muted-foreground">{description}</p>}
      </div>
      {action && (
        <div className="animate-fade-in" style={{ animationDelay: "0.15s" }}>
          <Button onClick={action.onClick} variant="default">
            {action.label}
          </Button>
        </div>
      )}
    </div>
  );
}
