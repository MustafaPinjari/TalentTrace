import React from "react";

interface IdCardRibbonProps {
  compact?: boolean;
}

/**
 * Physical-style diagonal TalentTrace lanyard ribbon, silver D-ring, and swivel clasp hook
 * engineered with crisp vector geometry so PNG and PDF exports preserve exact metallic gradients.
 */
export function IdCardRibbon({ compact = false }: IdCardRibbonProps) {
  const height = compact ? 112 : 138;
  return (
    <div
      className="relative z-20 flex w-full select-none flex-col items-center pointer-events-none"
      style={{ height: `${height}px`, marginBottom: "-30px" }}
      aria-hidden="true"
    >
      <svg
        viewBox="0 0 620 156"
        className="h-full w-full overflow-visible"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          <linearGradient id="ttRibbonCoralLeft" x1="170" y1="0" x2="310" y2="95" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#FF6745" />
            <stop offset="65%" stopColor="#FF522E" />
            <stop offset="100%" stopColor="#D63B1D" />
          </linearGradient>
          <linearGradient id="ttRibbonCoralRight" x1="450" y1="0" x2="310" y2="95" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#FF6A48" />
            <stop offset="65%" stopColor="#FF532F" />
            <stop offset="100%" stopColor="#DC4021" />
          </linearGradient>
          <linearGradient id="ttRibbonPurpleFold" x1="298" y1="58" x2="365" y2="98" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#7C44D6" />
            <stop offset="55%" stopColor="#A974F2" />
            <stop offset="100%" stopColor="#C49AF9" />
          </linearGradient>
          <linearGradient id="ttRibbonYellowAccent" x1="335" y1="28" x2="395" y2="75" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#FFD252" />
            <stop offset="100%" stopColor="#F5A623" />
          </linearGradient>
          <linearGradient id="ttMetalSilver" x1="275" y1="78" x2="345" y2="152" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#EFF1F5" />
            <stop offset="28%" stopColor="#B8BDC7" />
            <stop offset="55%" stopColor="#F8F9FB" />
            <stop offset="82%" stopColor="#7E848E" />
            <stop offset="100%" stopColor="#C7CCD5" />
          </linearGradient>
          <linearGradient id="ttMetalDark" x1="285" y1="90" x2="335" y2="148" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#6D727C" />
            <stop offset="50%" stopColor="#454950" />
            <stop offset="100%" stopColor="#8C929C" />
          </linearGradient>
          <filter id="ttHookShadow" x="248" y="68" width="124" height="104" filterUnits="userSpaceOnUse">
            <feDropShadow dx="0" dy="4" stdDeviation="3.5" floodColor="#151313" floodOpacity="0.22" />
          </filter>
          <filter id="ttStrapShadow" x="145" y="-10" width="330" height="120" filterUnits="userSpaceOnUse">
            <feDropShadow dx="0" dy="5" stdDeviation="4" floodColor="#151313" floodOpacity="0.14" />
          </filter>
        </defs>

        {/* Metallic D-ring oval behind strap fold */}
        <g filter="url(#ttHookShadow)">
          <rect
            x="270"
            y="72"
            width="80"
            height="34"
            rx="17"
            stroke="url(#ttMetalSilver)"
            strokeWidth="7.5"
            fill="none"
          />
          <rect
            x="272"
            y="74"
            width="76"
            height="30"
            rx="15"
            stroke="#5C6069"
            strokeOpacity="0.35"
            strokeWidth="1.2"
            fill="none"
          />
        </g>

        {/* Right lanyard strap (under left crossover) */}
        <g filter="url(#ttStrapShadow)">
          <path
            d="M362 0 L438 0 L345 92 C333 102 315 102 303 94 L290 83 Z"
            fill="url(#ttRibbonCoralRight)"
          />
          {/* Yellow and purple diagonal chevron fold */}
          <path
            d="M332 45 C345 55 362 63 376 66 L364 78 C349 74 333 66 320 57 Z"
            fill="url(#ttRibbonYellowAccent)"
          />
          <path
            d="M294 68 C314 75 339 74 366 69 L345 92 C331 102 312 101 299 92 L286 80 Z"
            fill="url(#ttRibbonPurpleFold)"
          />
          {/* Right strap branding text */}
          <g transform="translate(384 18) rotate(-42)">
            <rect x="-14" y="-9" width="12" height="3.6" rx="1.6" fill="#FFFFFF" />
            <rect x="-9.8" y="-7.5" width="3.8" height="10" rx="1.6" fill="#FFFFFF" />
            <text
              x="2"
              y="1"
              fill="#FFFFFF"
              fontSize="14.5"
              fontWeight="700"
              letterSpacing="-0.3"
              fontFamily="Kodchasan, sans-serif"
            >
              Talen
            </text>
          </g>
        </g>

        {/* Left lanyard strap overlapping smoothly */}
        <g filter="url(#ttStrapShadow)">
          <path
            d="M180 0 L256 0 L330 84 C338 93 331 102 318 100 L296 96 L180 0 Z"
            fill="url(#ttRibbonCoralLeft)"
          />
          <path
            d="M245 78 L302 96 C320 102 336 96 331 85 L255 0 L240 0 Z"
            fill="#000000"
            fillOpacity="0.06"
          />
          {/* Left strap repeating branding */}
          <g transform="translate(226 16) rotate(42)">
            <rect x="-16" y="-8.5" width="12.5" height="3.8" rx="1.7" fill="#FFFFFF" />
            <rect x="-11.5" y="-7" width="3.9" height="10.2" rx="1.7" fill="#FFFFFF" />
            <text
              x="2"
              y="2"
              fill="#FFFFFF"
              fontSize="15.5"
              fontWeight="700"
              letterSpacing="-0.2"
              fontFamily="Kodchasan, sans-serif"
            >
              TalentTrace
            </text>
          </g>
        </g>

        {/* Swivel collar & brushed metallic clasp hooking into slot */}
        <g filter="url(#ttHookShadow)">
          {/* Collar ring around D-ring base */}
          <rect x="294" y="96" width="32" height="12" rx="5" fill="url(#ttMetalSilver)" stroke="#707580" strokeWidth="1" />
          {/* Swivel dome body */}
          <path
            d="M297 107 H323 L327 120 C328 124 325 128 320 128 H300 C295 128 292 124 293 120 Z"
            fill="url(#ttMetalSilver)"
            stroke="#6C717B"
            strokeWidth="1.2"
          />
          {/* Inner spring trigger tab */}
          <path
            d="M322 121 L331 126 C333 127.5 332 131 329 131.5 L322 131 Z"
            fill="url(#ttMetalDark)"
          />
          {/* Clasp main C-hook reaching cleanly into card slot */}
          <path
            d="M304 127 V143 C304 151.5 318 153 321 146"
            stroke="url(#ttMetalSilver)"
            strokeWidth="7.4"
            strokeLinecap="round"
            fill="none"
          />
          <path
            d="M302 127 V144 C302 153.5 320 155 323 146"
            stroke="#626771"
            strokeWidth="1.2"
            strokeLinecap="round"
            fill="none"
          />
          {/* Highlight glint & center rivet */}
          <circle cx="310" cy="117" r="3.4" fill="url(#ttMetalDark)" />
          <circle cx="309.2" cy="116.2" r="1.2" fill="#FFFFFF" fillOpacity="0.65" />
          <path d="M299 112 H319" stroke="#FFFFFF" strokeOpacity="0.7" strokeWidth="1.5" strokeLinecap="round" />
        </g>
      </svg>
    </div>
  );
}
