"use client";

import type { ReactNode } from "react";
import { useEffect } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Info,
  Search,
  UploadCloud,
  X,
} from "lucide-react";

import { EmptyFolderIllustration } from "@/components/illustrations/EditorialArtwork";

export type ButtonVariant = "primary" | "ink" | "secondary" | "lavender" | "danger" | "ghost";
export type ButtonSize = "sm" | "md" | "lg";

const BUTTON_VARIANTS: Record<ButtonVariant, string> = {
  primary:
    "bg-[#ff5734] text-white border-[1.5px] border-[#151313] hover:bg-[#e84826] hover:-translate-y-0.5 shadow-[0_4px_0_#151313] hover:shadow-[0_5px_0_#151313] active:translate-y-[2px] active:shadow-[0_1px_0_#151313]",
  ink:
    "bg-[#151313] text-[#f7f7f5] border-[1.5px] border-[#151313] hover:bg-[#2a2727] hover:-translate-y-0.5 shadow-[0_4px_0_rgba(21,19,19,0.28)] active:translate-y-[1px]",
  secondary:
    "bg-white text-[#151313] border-[1.5px] border-[#d6d3cb] hover:border-[#151313] hover:bg-[#efeee9] shadow-[0_3px_0_rgba(21,19,19,0.08)]",
  lavender:
    "bg-[#f2eafe] text-[#151313] border-[1.5px] border-[#151313] hover:bg-[#e5d5fc] hover:-translate-y-0.5 shadow-[0_3px_0_#151313]",
  danger:
    "bg-[#fee4e2] text-[#a61d14] border-[1.5px] border-[#a61d14] hover:bg-[#fbd0cc] shadow-[0_3px_0_rgba(166,29,20,0.22)]",
  ghost:
    "bg-transparent text-[#4a4746] border border-transparent hover:bg-[#efeee9] hover:text-[#151313]",
};

const BUTTON_SIZES: Record<ButtonSize, string> = {
  sm: "min-h-9 px-3.5 py-1.5 text-[13px] rounded-xl gap-2",
  md: "min-h-11 px-5 py-2 text-[15px] rounded-xl gap-2",
  lg: "min-h-12 px-6 py-2.5 text-base rounded-2xl gap-2.5",
};

export function Button({
  variant = "secondary",
  size = "md",
  className = "",
  type = "button",
  children,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  size?: ButtonSize;
}) {
  return (
    <button
      type={type}
      className={`inline-flex items-center justify-center font-semibold transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#ff5734] focus-visible:ring-offset-2 focus-visible:ring-offset-[#f7f7f5] disabled:pointer-events-none disabled:opacity-45 cursor-pointer ${BUTTON_VARIANTS[variant]} ${BUTTON_SIZES[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

export const fieldBaseClass =
  "w-full rounded-xl border-[1.5px] border-[#d6d3cb] bg-white px-4 text-[15px] text-[#151313] placeholder:text-[#6e6a68] shadow-[0_2px_0_rgba(21,19,19,0.05)] transition-all focus:border-[#151313] focus:outline-none focus:ring-2 focus:ring-[#be94f5]/60";

export function Input({
  className = "",
  ...props
}: React.InputHTMLAttributes<HTMLInputElement>) {
  return <input className={`${fieldBaseClass} h-11 ${className}`} {...props} />;
}

export function Textarea({
  className = "",
  ...props
}: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={`${fieldBaseClass} min-h-[96px] py-3 ${className}`} {...props} />;
}

export function Select({
  className = "",
  children,
  ...props
}: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={`${fieldBaseClass} h-11 cursor-pointer ${className}`} {...props}>
      {children}
    </select>
  );
}

export function SearchField({
  value,
  onChange,
  placeholder = "Search...",
  className = "",
}: {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  className?: string;
}) {
  return (
    <div className={`relative ${className}`}>
      <Search
        aria-hidden="true"
        className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#6e6a68]"
      />
      <input
        type="search"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className={`${fieldBaseClass} h-11 pl-10`}
      />
    </div>
  );
}

export type BadgeTone =
  | "neutral"
  | "accent"
  | "lavender"
  | "yellow"
  | "success"
  | "warning"
  | "danger"
  | "info";

const BADGE_TONES: Record<BadgeTone, string> = {
  neutral: "border-[#d6d3cb] bg-[#efeee9] text-[#4a4746]",
  accent: "border-[#ffb19e] bg-[#ffe8e2] text-[#a6290e]",
  lavender: "border-[#be94f5] bg-[#f2eafe] text-[#5a3494]",
  yellow: "border-[#151313] bg-[#fccc42] text-[#151313]",
  success: "border-[#7fd4a6] bg-[#dcf7e8] text-[#146c43]",
  warning: "border-[#f3c653] bg-[#fef3c7] text-[#7c4d00]",
  danger: "border-[#f59d96] bg-[#fee4e2] text-[#a61d14]",
  info: "border-[#be94f5] bg-[#f2eafe] text-[#5a3494]",
};

export function Badge({
  children,
  tone = "neutral",
  className = "",
}: {
  children: ReactNode;
  tone?: BadgeTone;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[13px] font-semibold ${BADGE_TONES[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function Card({
  children,
  className = "",
  highlight = "none",
}: {
  children: ReactNode;
  className?: string;
  highlight?: "none" | "ink" | "lavender" | "yellow";
}) {
  const highlightStyles = {
    none: "border-[1.5px] border-[#d8d4ca] bg-white shadow-[0_6px_20px_rgba(21,19,19,0.06),0_3px_0_rgba(21,19,19,0.08)]",
    ink: "border-2 border-[#151313] bg-white shadow-[0_6px_0_#151313]",
    lavender: "border-2 border-[#151313] bg-[#f2eafe] shadow-[0_6px_0_#151313]",
    yellow: "border-2 border-[#151313] bg-[#fef5d4] shadow-[0_6px_0_#151313]",
  };
  return (
    <div className={`rounded-2xl p-6 sm:p-7 ${highlightStyles[highlight]} ${className}`}>
      {children}
    </div>
  );
}

export function Skeleton({ className = "h-6 w-full" }: { className?: string }) {
  return <div className={`animate-pulse rounded-xl bg-[#e8e5dc] ${className}`} />;
}

export function DashboardLoadingSkeleton() {
  return (
    <div className="space-y-6">
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {[1, 2, 3, 4].map((idx) => (
          <Card key={idx}>
            <Skeleton className="h-4 w-28" />
            <Skeleton className="mt-4 h-9 w-24" />
            <Skeleton className="mt-3 h-4 w-36" />
          </Card>
        ))}
      </div>
      <Card>
        <Skeleton className="h-6 w-56" />
        <div className="mt-5 space-y-3">
          <Skeleton className="h-14 w-full" />
          <Skeleton className="h-14 w-full" />
          <Skeleton className="h-14 w-3/4" />
        </div>
      </Card>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-[#d6d3cb] bg-[#f7f7f5] px-6 py-12 text-center shadow-[inset_0_2px_6px_rgba(21,19,19,0.03)]">
      <EmptyFolderIllustration className="h-20 w-24" />
      <h3 className="mt-4 text-lg font-bold text-[#151313]">{title}</h3>
      <p className="mt-1.5 max-w-md text-[15px] text-[#4a4746]">{description}</p>
      {action ? <div className="mt-5">{action}</div> : null}
    </div>
  );
}

export function InlineAlert({
  tone,
  message,
  onDismiss,
}: {
  tone: "error" | "success" | "info" | "warning";
  message: string;
  onDismiss?: () => void;
}) {
  const styles = {
    error: "border-[1.5px] border-[#a61d14] bg-[#fee4e2] text-[#a61d14] shadow-[0_3px_0_rgba(166,29,20,0.2)]",
    success: "border-[1.5px] border-[#146c43] bg-[#dcf7e8] text-[#146c43] shadow-[0_3px_0_rgba(20,108,67,0.2)]",
    warning: "border-[1.5px] border-[#7c4d00] bg-[#fef3c7] text-[#7c4d00] shadow-[0_3px_0_rgba(124,77,0,0.2)]",
    info: "border-[1.5px] border-[#151313] bg-[#f2eafe] text-[#151313] shadow-[0_3px_0_#151313]",
  };
  const Icon =
    tone === "error"
      ? AlertTriangle
      : tone === "success"
        ? CheckCircle2
        : Info;
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={`flex items-start justify-between gap-3 rounded-xl px-4 py-3.5 text-[15px] font-medium ${styles[tone]}`}
    >
      <div className="flex items-start gap-3">
        <Icon className="mt-0.5 h-5 w-5 shrink-0" />
        <span>{message}</span>
      </div>
      {onDismiss ? (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss message"
          className="rounded p-1 opacity-75 hover:opacity-100"
        >
          <X className="h-4 w-4" />
        </button>
      ) : null}
    </div>
  );
}

export function PaginationFooter({
  page,
  totalPages,
  totalCount,
  onPageChange,
}: {
  page: number;
  totalPages: number;
  totalCount?: number;
  onPageChange: (nextPage: number) => void;
}) {
  if (totalPages <= 1) return null;
  return (
    <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[#e8e5dc] pt-4 text-sm text-[#4a4746]">
      <span className="tt-tabular font-semibold">
        Page {page} of {totalPages}
        {totalCount !== undefined ? ` · ${totalCount} total` : ""}
      </span>
      <div className="flex items-center gap-2.5">
        <Button
          size="sm"
          variant="secondary"
          disabled={page <= 1}
          onClick={() => onPageChange(Math.max(1, page - 1))}
        >
          <ChevronLeft className="h-4 w-4" />
          Previous
        </Button>
        <Button
          size="sm"
          variant="secondary"
          disabled={page >= totalPages}
          onClick={() => onPageChange(Math.min(totalPages, page + 1))}
        >
          Next
          <ChevronRight className="h-4 w-4" />
        </Button>
      </div>
    </div>
  );
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  confirmVariant = "danger",
  onConfirm,
  onCancel,
  busy = false,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  confirmVariant?: ButtonVariant;
  onConfirm: () => void | Promise<void>;
  onCancel: () => void;
  busy?: boolean;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onCancel();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onCancel]);

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="tt-confirm-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#151313]/50 p-4 backdrop-blur-[2px]"
    >
      <div className="w-full max-w-lg rounded-2xl border-2 border-[#151313] bg-white p-7 shadow-[0_10px_0_#151313]">
        <h3 id="tt-confirm-title" className="text-xl font-bold text-[#151313]">
          {title}
        </h3>
        <p className="mt-2.5 text-[15px] leading-relaxed text-[#4a4746]">{description}</p>
        <div className="mt-6 flex justify-end gap-3">
          <Button variant="secondary" size="md" onClick={onCancel} disabled={busy}>
            Cancel
          </Button>
          <Button variant={confirmVariant} size="md" onClick={() => void onConfirm()} disabled={busy}>
            {busy ? "Processing..." : confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}

export function Drawer({
  open,
  title,
  subtitle,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  subtitle?: string;
  onClose: () => void;
  children: ReactNode;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      className="fixed inset-0 z-50 flex justify-end bg-[#151313]/45 backdrop-blur-[2px]"
    >
      <div className="flex h-full w-full max-w-2xl flex-col border-l-2 border-[#151313] bg-[#f7f7f5] shadow-[-12px_0_32px_rgba(21,19,19,0.2)]">
        <div className="flex items-start justify-between gap-4 border-b border-[#d8d4ca] bg-white px-7 py-5">
          <div>
            <h3 className="text-xl font-bold text-[#151313]">{title}</h3>
            {subtitle ? <p className="mt-1 text-sm text-[#6e6a68]">{subtitle}</p> : null}
          </div>
          <Button size="sm" variant="secondary" onClick={onClose} aria-label="Close drawer">
            <X className="h-4 w-4" />
          </Button>
        </div>
        <div className="flex-1 overflow-y-auto p-7">{children}</div>
      </div>
    </div>
  );
}

export function FileUploadDropzone({
  file,
  onFileSelect,
  accept = ".pdf,.png,.jpg,.jpeg,.webp,.zip",
  hint = "PDF, PNG, JPEG, WEBP, or ZIP · validated via magic-byte inspection",
}: {
  file: File | null;
  onFileSelect: (file: File | null) => void;
  accept?: string;
  hint?: string;
}) {
  return (
    <label className="flex min-h-[104px] cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-[#151313]/40 bg-[#f2eafe]/65 px-5 py-5 text-center shadow-[0_3px_0_rgba(21,19,19,0.06)] transition-colors hover:border-[#151313] hover:bg-[#f2eafe]">
      <UploadCloud className="h-6 w-6 text-[#5a3494]" />
      <span className="text-[15px] font-semibold text-[#151313]">
        {file ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)` : "Attach verification file (optional)"}
      </span>
      <span className="text-xs text-[#4a4746]">{hint}</span>
      <input
        type="file"
        accept={accept}
        onChange={(e) => onFileSelect(e.target.files?.[0] ?? null)}
        className="sr-only"
      />
    </label>
  );
}
