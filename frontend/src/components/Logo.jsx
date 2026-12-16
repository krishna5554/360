export function LogoMark({ size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <path
        d="M22 9.5c-1.6-1.4-3.7-2-6-2-3.6 0-6 1.9-6 4.6 0 5.6 11.5 3.4 11.5 8.3 0 2-2 3.6-5.3 3.6-2.5 0-4.6-.9-6.2-2.4"
        fill="none"
        stroke="#1d9bf0"
        strokeWidth="3"
        strokeLinecap="round"
      />
      <path
        d="M9 22l4-4M19 10l4-4"
        stroke="#0b4f9c"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
    </svg>
  );
}
