import React from "react";

export function BrandLogo({ size = 34, showText = true, subtitle = null }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="shrink-0"
      >
        <rect width="40" height="40" rx="10" className="fill-indigo-600 dark:fill-indigo-500" />
        <path
          d="M20 9L31 14.5L20 20L9 14.5L20 9Z"
          stroke="white"
          strokeWidth="2.1"
          strokeLinejoin="round"
        />
        <path
          d="M12.5 17.5V24.5C12.5 27.2 15.8 29.5 20 29.5C24.2 29.5 27.5 27.2 27.5 24.5V17.5"
          stroke="white"
          strokeWidth="2.1"
          strokeLinecap="round"
        />
        <circle cx="30" cy="24" r="2.2" className="fill-sky-300" />
        <path d="M30 15.5V21.5" stroke="#7DD3FC" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
      {showText && (
        <div className="leading-tight">
          <div className="font-display text-lg font-bold tracking-tight text-slate-900 dark:text-white">
            Campus<span className="text-indigo-600 dark:text-indigo-400">IQ</span>
          </div>
          {subtitle && (
            <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">{subtitle}</div>
          )}
        </div>
      )}
    </div>
  );
}
