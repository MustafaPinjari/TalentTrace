export function AuthStoryIllustration({ className = "w-full h-auto" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 480 320"
      fill="none"
      aria-hidden="true"
      className={className}
    >
      {/* Subtle architectural arc paths */}
      <circle cx="240" cy="160" r="138" stroke="#e4e1d8" strokeWidth="1.5" />
      <circle cx="330" cy="115" r="78" stroke="#e4e1d8" strokeWidth="1.5" />

      {/* Accent geometric blocks */}
      <rect x="44" y="182" width="134" height="86" rx="16" fill="#be94f5" stroke="#151313" strokeWidth="2" />
      <rect x="192" y="196" width="128" height="72" rx="16" fill="#fccc42" stroke="#151313" strokeWidth="2" />
      <rect x="284" y="54" width="146" height="108" rx="18" fill="#ffffff" stroke="#151313" strokeWidth="2" />

      {/* Evidence trace card inside top-right block */}
      <rect x="302" y="72" width="76" height="20" rx="6" fill="#f2eafe" stroke="#151313" strokeWidth="1.5" />
      <line x1="304" y1="108" x2="404" y2="108" stroke="#151313" strokeWidth="2.5" strokeLinecap="round" />
      <line x1="304" y1="122" x2="386" y2="122" stroke="#6e6a68" strokeWidth="2" strokeLinecap="round" />
      <circle cx="404" cy="142" r="9" fill="#ff5734" stroke="#151313" strokeWidth="1.75" />
      <path d="M400 142.2L403 145L408.5 139" stroke="#ffffff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />

      {/* Student dossier card top-left */}
      <rect x="58" y="48" width="194" height="114" rx="18" fill="#ffffff" stroke="#151313" strokeWidth="2" />
      <circle cx="90" cy="86" r="18" fill="#fccc42" stroke="#151313" strokeWidth="1.75" />
      <circle cx="90" cy="81" r="6" fill="#151313" />
      <path d="M78 98C81 92 99 92 102 98" stroke="#151313" strokeWidth="2" strokeLinecap="round" />
      <line x1="120" y1="78" x2="224" y2="78" stroke="#151313" strokeWidth="2.5" strokeLinecap="round" />
      <line x1="120" y1="92" x2="196" y2="92" stroke="#6e6a68" strokeWidth="2" strokeLinecap="round" />
      <rect x="74" y="120" width="68" height="24" rx="8" fill="#ff5734" stroke="#151313" strokeWidth="1.5" />
      <rect x="150" y="120" width="84" height="24" rx="8" fill="#f7f7f5" stroke="#151313" strokeWidth="1.5" />

      {/* Trace trajectory line connecting cards */}
      <path
        d="M111 182C111 168 134 170 155 162M252 105H284M256 196C262 178 292 174 334 162"
        stroke="#151313"
        strokeWidth="2"
        strokeLinecap="round"
        strokeDasharray="5 5"
      />

      {/* Sparkle stars */}
      <path d="M266 36L270 46L280 50L270 54L266 64L262 54L252 50L262 46L266 36Z" fill="#fccc42" stroke="#151313" strokeWidth="1.5" />
      <path d="M402 214L405 222L413 225L405 228L402 236L399 228L391 225L399 222L402 214Z" fill="#be94f5" stroke="#151313" strokeWidth="1.5" />

      {/* Verification metric lines in bottom cards */}
      <line x1="64" y1="214" x2="152" y2="214" stroke="#151313" strokeWidth="3" strokeLinecap="round" />
      <line x1="64" y1="232" x2="128" y2="232" stroke="#151313" strokeWidth="2" strokeLinecap="round" />
      <line x1="212" y1="224" x2="296" y2="224" stroke="#151313" strokeWidth="3" strokeLinecap="round" />
      <line x1="212" y1="242" x2="270" y2="242" stroke="#151313" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

export function CareerGrowthIllustration({ className = "w-28 h-24" }: { className?: string }) {
  return (
    <svg viewBox="0 0 140 110" fill="none" aria-hidden="true" className={className}>
      <rect x="14" y="66" width="24" height="30" rx="6" fill="#be94f5" stroke="#151313" strokeWidth="1.75" />
      <rect x="50" y="46" width="24" height="50" rx="6" fill="#fccc42" stroke="#151313" strokeWidth="1.75" />
      <rect x="86" y="22" width="24" height="74" rx="6" fill="#ff5734" stroke="#151313" strokeWidth="1.75" />
      <path d="M18 52L58 30L98 10" stroke="#151313" strokeWidth="2" strokeLinecap="round" />
      <circle cx="98" cy="10" r="4.5" fill="#ffffff" stroke="#151313" strokeWidth="1.75" />
    </svg>
  );
}

export function EmptyFolderIllustration({ className = "w-24 h-20" }: { className?: string }) {
  return (
    <svg viewBox="0 0 120 96" fill="none" aria-hidden="true" className={className}>
      <path
        d="M14 26C14 21.5817 17.5817 18 22 18H44L52 26H98C102.418 26 106 29.5817 106 34V74C106 78.4183 102.418 82 98 82H22C17.5817 82 14 78.4183 14 74V26Z"
        fill="#f2eafe"
        stroke="#151313"
        strokeWidth="1.75"
      />
      <rect x="34" y="42" width="52" height="8" rx="4" fill="#ffffff" stroke="#151313" strokeWidth="1.5" />
      <rect x="34" y="56" width="36" height="8" rx="4" fill="#fccc42" stroke="#151313" strokeWidth="1.5" />
    </svg>
  );
}
