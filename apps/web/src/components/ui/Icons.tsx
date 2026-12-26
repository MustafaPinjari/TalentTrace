import {
  ArrowRight,
  Check,
  GitBranch,
  ShieldCheck,
  Terminal,
  UserCheck,
} from "lucide-react";

interface IconProps {
  className?: string;
}

export function CheckIcon({ className = "h-4 w-4" }: IconProps) {
  return <Check aria-hidden="true" className={className} />;
}

export function GitBranchIcon({ className = "h-4 w-4" }: IconProps) {
  return <GitBranch aria-hidden="true" className={className} />;
}

export function ShieldCheckIcon({ className = "h-4 w-4" }: IconProps) {
  return <ShieldCheck aria-hidden="true" className={className} />;
}

export function TerminalIcon({ className = "h-4 w-4" }: IconProps) {
  return <Terminal aria-hidden="true" className={className} />;
}

export function UserCheckIcon({ className = "h-4 w-4" }: IconProps) {
  return <UserCheck aria-hidden="true" className={className} />;
}

export function ArrowRightIcon({ className = "h-4 w-4" }: IconProps) {
  return <ArrowRight aria-hidden="true" className={className} />;
}
