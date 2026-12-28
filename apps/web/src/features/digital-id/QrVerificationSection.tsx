"use client";

import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { Link2 } from "lucide-react";

interface QrVerificationSectionProps {
  verificationUrl: string;
  credentialCode: string;
  credentialStatus: "verified" | "pending_verification" | "revoked" | "expired";
  compact?: boolean;
}

/**
 * Generates an inline scannable QR data URL framed inside TalentTrace purple corner brackets
 * paired with the verification status headline and credential identifier pill.
 */
export function QrVerificationSection({
  verificationUrl,
  credentialCode,
  credentialStatus,
}: QrVerificationSectionProps) {
  const [qrDataUrl, setQrDataUrl] = useState<string>("");

  useEffect(() => {
    let active = true;
    QRCode.toDataURL(verificationUrl, {
      errorCorrectionLevel: "M",
      margin: 1,
      width: 240,
      color: {
        dark: "#151313",
        light: "#FFFFFF",
      },
    })
      .then((url) => {
        if (active) setQrDataUrl(url);
      })
      .catch(() => {
        if (active) setQrDataUrl("");
      });
    return () => {
      active = false;
    };
  }, [verificationUrl]);

  const statusHeadline =
    credentialStatus === "revoked"
      ? "CREDENTIAL REVOKED"
      : credentialStatus === "expired"
        ? "CREDENTIAL EXPIRED"
        : credentialStatus === "pending_verification"
          ? "SCAN STATUS"
          : "SCAN TO VERIFY";

  return (
    <div className="flex items-center gap-3.5">
      {/* Purple L-bracket QR Frame */}
      <div className="relative h-[86px] w-[86px] shrink-0 rounded-[12px] bg-white p-[7px] shadow-[0_2px_10px_rgba(21,19,19,0.06)]">
        {/* Top-left bracket */}
        <span className="pointer-events-none absolute top-0 left-0 h-4 w-4 rounded-tl-[10px] border-t-[2.5px] border-l-[2.5px] border-[#8E5CF6]" />
        {/* Top-right bracket */}
        <span className="pointer-events-none absolute top-0 right-0 h-4 w-4 rounded-tr-[10px] border-t-[2.5px] border-r-[2.5px] border-[#8E5CF6]" />
        {/* Bottom-left bracket */}
        <span className="pointer-events-none absolute bottom-0 left-0 h-4 w-4 rounded-bl-[10px] border-b-[2.5px] border-l-[2.5px] border-[#8E5CF6]" />
        {/* Bottom-right bracket */}
        <span className="pointer-events-none absolute right-0 bottom-0 h-4 w-4 rounded-br-[10px] border-r-[2.5px] border-b-[2.5px] border-[#8E5CF6]" />

        {qrDataUrl ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={qrDataUrl}
            alt={`QR code verifying ${credentialCode}`}
            className="h-full w-full rounded-[4px] object-contain"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center rounded bg-[#f7f7f5] text-[9px] font-bold text-[#6e6a68]">
            QR
          </div>
        )}
      </div>

      {/* Text & Credential ID Pill */}
      <div className="min-w-0">
        <p className="text-[15.5px] leading-tight font-extrabold tracking-tight text-[#151313]">
          {statusHeadline}
        </p>
        <p className="mt-0.5 text-[11.5px] font-medium text-[#3b3736]">
          TalentTrace Verified Profile
        </p>
        <div className="mt-1.5 inline-flex max-w-full items-center gap-1.5 rounded-full bg-[#EFE5FD] px-2.5 py-1 text-[10.5px] font-bold text-[#2b174f]">
          <Link2 className="h-3 w-3 shrink-0 text-[#7A44D5]" />
          <span className="truncate font-mono">{credentialCode}</span>
        </div>
      </div>
    </div>
  );
}
