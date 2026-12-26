export function BrandMonogram({ size = 36 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      aria-hidden="true"
      className="shrink-0"
    >
      {/* Lavender orbital swoosh matching official TalentTrace logo */}
      <path
        d="M11 32C6 29 7 21 18 15C29 9 40 10 41 16C42 22 33 30 22 34"
        stroke="#be94f5"
        strokeWidth="3"
        strokeLinecap="round"
      />
      {/* Stem */}
      <path
        d="M21 18H29V35C29 37.7614 26.7614 40 24 40C21.2386 40 19 37.7614 19 35V20C19 18.8954 19.8954 18 21 18Z"
        fill="#7c4dff"
      />
      {/* Coral top sweep */}
      <path
        d="M9 17C9 13.6863 11.6863 11 15 11H31C27 11 23 15 21 21H12C10.3431 21 9 19.6569 9 17Z"
        fill="#ff5734"
      />
      {/* Sunshine yellow right wing */}
      <path
        d="M21 21C22.8 14.8 27 11 33.5 11C36.5376 11 39 13.4624 39 16.5C39 18.9853 36.9853 21 34.5 21H21Z"
        fill="#fccc42"
      />
      {/* Yellow 4-point sparkle */}
      <path
        d="M35 5L36.3 8.2L39.5 9.5L36.3 10.8L35 14L33.7 10.8L30.5 9.5L33.7 8.2L35 5Z"
        fill="#fccc42"
      />
    </svg>
  );
}

export function BrandMark({
  size = 36,
  showWordmark = false,
  dark = false,
}: {
  size?: number;
  showWordmark?: boolean;
  dark?: boolean;
}) {
  if (showWordmark && !dark) {
    return (
      /* Official TalentTrace full logo blended onto light warm surfaces */
      // eslint-disable-next-line @next/next/no-img-element
      <img
        src="/brand/talenttrace-logo.png"
        alt="TalentTrace — Skills. Evidence. Opportunities."
        style={{ height: size }}
        className="w-auto max-w-full object-contain mix-blend-multiply select-none"
      />
    );
  }

  if (showWordmark && dark) {
    return (
      <div className="inline-flex items-center gap-3">
        <BrandMonogram size={Math.round(size * 0.95)} />
        <div className="leading-none">
          <span className="text-xl font-bold tracking-tight text-[#f7f7f5]">
            Talent<span className="text-[#ff5734]">Trace</span>
          </span>
          <p className="mt-1 text-[10px] font-semibold tracking-[0.2em] text-[#be94f5]">
            SKILLS · EVIDENCE · OPPORTUNITIES
          </p>
        </div>
      </div>
    );
  }

  return <BrandMonogram size={size} />;
}
