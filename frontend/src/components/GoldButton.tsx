import { forwardRef, type ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

type Variant = "primary" | "secondary" | "ghost";

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
}

export const GoldButton = forwardRef<HTMLButtonElement, Props>(
  ({ className, variant = "primary", children, ...props }, ref) => {
    const variants: Record<Variant, string> = {
      primary: "btn-game",
      secondary: "btn-game btn-game-ghost",
      ghost: "btn-game btn-game-blue",
    };
    return (
      <button ref={ref} className={cn(variants[variant], className)} {...props}>
        {children}
      </button>
    );
  }
);
GoldButton.displayName = "GoldButton";

