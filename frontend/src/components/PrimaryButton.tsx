import type { ButtonHTMLAttributes, ReactNode } from "react";

interface PrimaryButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  children: ReactNode;
  quiet?: boolean;
}

export function PrimaryButton({ children, quiet = false, className = "", ...props }: PrimaryButtonProps) {
  return (
    <button className={`primary-button ${quiet ? "primary-button--quiet" : ""} ${className}`} {...props}>
      {children}
    </button>
  );
}
