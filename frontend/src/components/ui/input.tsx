import * as React from "react";

import { cn } from "@/lib/utils";

export type InputProps = React.InputHTMLAttributes<HTMLInputElement> & {
  error?: boolean;
};

const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ className, type, error = false, ...props }, ref) => {
    return (
      <input
        type={type}
        aria-invalid={error}
        className={cn(
          "flex h-10 w-full rounded-xl border bg-card px-3 py-2 text-sm shadow-xs transition-all duration-150 placeholder:text-muted-foreground/50",
          "hover:border-muted-foreground/40",
          "focus:border-primary focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-primary/15",
          error
            ? "border-destructive/60 focus:border-destructive focus-visible:ring-destructive/15"
            : "border-border",
          "disabled:cursor-not-allowed disabled:opacity-50",
          className,
        )}
        ref={ref}
        {...props}
      />
    );
  },
);
Input.displayName = "Input";

export { Input };
