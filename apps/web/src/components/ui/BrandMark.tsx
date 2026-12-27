export function BrandMonogram({ size = 36 }: { size?: number }) {
  return (
    /* Official TalentTrace square app icon emblem */
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src="/brand/talenttrace-icon.png"
      alt="TalentTrace icon"
      width={size}
      height={size}
      style={{ width: size, height: size }}
      className="shrink-0 rounded-xl object-cover shadow-[0_2px_0_rgba(21,19,19,0.16)] select-none"
    />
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
