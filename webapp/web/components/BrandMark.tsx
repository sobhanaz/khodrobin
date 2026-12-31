/* The dashboard's high-beam lamp. In a right-to-left header the lamp stands first
   and its beams fall on the name beside it. Drawn heavy: a browser tab is sixteen
   pixels wide. The same drawing, with its colours written out, is app/icon.svg. */
export default function BrandMark({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true" className="shrink-0 text-accent">
      <path d="M37 13h3a19 19 0 0 1 0 38h-3c-3.4-5.6-5-12-5-19s1.6-13.4 5-19Z" fill="currentColor" />
      <path d="M5 15h20M5 23.5h17M5 32h16M5 40.5h17M5 49h20" stroke="currentColor" strokeWidth="5" strokeLinecap="round" />
    </svg>
  );
}
