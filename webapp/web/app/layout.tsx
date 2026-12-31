import type { Metadata } from 'next';
import Link from 'next/link';
import { Fragment } from 'react';
import './globals.css';
import AccountLink from '@/components/account/AccountLink';
import BrandMark from '@/components/BrandMark';
import CorpusBadge from '@/components/CorpusBadge';
import ErrorReports from '@/components/ErrorReports';
import { navItems } from '@/lib/nav';
import { siteUrl } from '@/lib/site';

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl()),
  title: 'نوربالا — همه‌ی آگهی‌های یک خودرو، با نور کافی',
  description:
    'آگهی‌های خودروی کارکرده از پنج سایت، کنار هم: همین خودرو کجا چند است، '
    + 'هر عدد از کجا آمده، و کجا شواهد برای حرف زدن کم است.',
  openGraph: { siteName: 'نوربالا', locale: 'fa_IR', type: 'website' },
  twitter: { card: 'summary_large_image' },
};

// The seller links only where the deploy holder has turned them on (lib/nav.ts).
const NAV = navItems(process.env.NEXT_PUBLIC_SELLER_LISTINGS);

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fa" dir="rtl">
      <head>
        {/* The fonts are the site's own (globals.css). Every page's text is
            Persian, so the Arabic-script subset is asked for at once rather
            than when the stylesheet is read. */}
        <link rel="preload" href="/fonts/vazirmatn-arabic-wght-normal.woff2" as="font"
              type="font/woff2" crossOrigin="" />
      </head>
      <body>
        <ErrorReports />
        <header className="glass-bar sm:sticky top-0 z-40 border-b">
          {/* On a phone the logo and the badge share a row and the nav is the
              next one, a single row that scrolls sideways: wrapped, it took
              three rows and a third of the first screen. The same two rows
              hold up to 1280 px, below which the three do not fit in one;
              from there they stand in one row as before. */}
          <div className="mx-auto max-w-[1100px] px-5 py-4 flex items-center
                          gap-x-5 gap-y-3 flex-wrap">
            <Link href="/" className="order-1 flex items-center gap-2.5 no-underline">
              <BrandMark />
              <span className="text-[21px] font-bold text-ink">نوربالا</span>
            </Link>

            <nav className="order-3 xl:order-2 w-full xl:w-auto xl:mr-auto -mx-5 px-5
                            xl:mx-0 xl:px-0 flex gap-1 flex-nowrap xl:flex-wrap
                            overflow-x-auto xl:overflow-visible text-[13px]
                            [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
              {NAV.map((n) => (
                <Link
                  key={n.href}
                  href={n.href}
                  className="shrink-0 whitespace-nowrap px-3 py-1.5 rounded-full text-ink-2
                             hover:text-ink hover:bg-sunk transition-colors"
                >
                  {n.fa}
                </Link>
              ))}
            </nav>

            {/* Persistent, on every screen. Not a title card — see
                webapp/api/corpus.py and docs/DEMO_SCRIPT.md. */}
            <div className="order-2 xl:order-3 mr-auto xl:mr-0 flex items-center gap-2">
              <CorpusBadge />
              <AccountLink />
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-[1100px] px-5 py-8 pb-20">
          {/* The page sits in a keyed fragment, not straight under <main>.
              The router element that carries it names the error page's
              module (app/error.tsx) among its props, so where that script
              has not yet run when React hydrates, the element arrives as a
              lazy node and suspends the fiber that holds it. The React that
              Next 15.5 bundles (a 19.2 canary) replays a suspended <main> by
              claiming its server node again from inside it: that fails as
              React's error 418, and the whole page is drawn again. A
              fragment claims no node, so its replay is safe. React 19.3
              fixes the replay itself; the e2e walk (e2e/routes.mjs) reads
              every page for such an element straight under an HTML one. */}
          <Fragment key="page">{children}</Fragment>
        </main>

        <footer className="glass-bar border-t mt-10">
          <div className="mx-auto max-w-[1100px] px-5 py-7 text-[12.5px]
                          text-ink-3 flex flex-wrap gap-x-8 gap-y-2
                          justify-between">
            <p className="m-0 max-w-[62ch] leading-7">
              هیچ عددی در نوربالا بدون درجه‌ی شواهدش نمایش داده نمی‌شود. وقتی
              برآوردگر از دروازه‌ی پذیرش عبور نکرده باشد، رتبه‌بندی سرو نمی‌شود —
              شواهد را نشان می‌دهد و توصیه نمی‌دهد. آگهی‌ها مال سایت‌های خودشان است
              و هر کدام به صفحه‌ی اصلی‌اش لینک دارد.
            </p>
            <p className="m-0 flex flex-wrap gap-x-5 gap-y-2">
              <Link href="/before-buying" className="text-ink-2">پیش از خرید</Link>
              <Link href="/faq" className="text-ink-2">پرسش‌ها</Link>
              <Link href="/contact" className="text-ink-2">تماس</Link>
              <a href="https://github.com/sobhanaz/nurbala" className="text-ink-2 num" rel="noopener noreferrer">GitHub ↗</a>
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
