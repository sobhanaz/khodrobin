/** @type {import('next').NextConfig} */

// Headers every page is served with (2026-10-30). The policy allows what the
// site uses and nothing else: its own scripts and styles -- inline as well,
// which the App Router's hydration needs -- its own fonts (public/fonts; no
// longer Google's), images from itself and data: URLs, connections to itself
// (the API is behind the same origin), and no frame, plugin or base
// elsewhere -- but Cloudflare's Turnstile, its script and its frame, where
// the build was given its site key (components/Turnstile.tsx). It is sent in
// production only: the development server evaluates code it is sent, which
// the policy forbids.
const TURNSTILE = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY ? ' https://challenges.cloudflare.com' : '';
const CSP = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${TURNSTILE}`,
  "style-src 'self' 'unsafe-inline'",
  "font-src 'self' data:",
  "img-src 'self' data: blob:",
  "connect-src 'self'",
  `frame-src 'self'${TURNSTILE}`,
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "object-src 'none'",
].join('; ');

const SECURITY_HEADERS = [
  { key: 'Strict-Transport-Security', value: 'max-age=63072000; includeSubDomains' },
  { key: 'X-Frame-Options', value: 'DENY' },
  { key: 'X-Content-Type-Options', value: 'nosniff' },
  { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
  { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=(), payment=()' },
  { key: 'Cross-Origin-Opener-Policy', value: 'same-origin' },
];

const nextConfig = {
  // Which framework serves the page is nobody's business but the operator's.
  poweredByHeader: false,
  // The site's own image (webapp/web/Dockerfile) runs the standalone server
  // Next.js writes: the files the server needs and nothing else. Set only
  // there, so a build elsewhere -- Vercel's, CI's -- is as it was.
  ...(process.env.NURBALA_SITE_STANDALONE === '1' ? { output: 'standalone' } : {}),
  // Marketplaces' photos, by way of this origin: a visitor's browser asks no
  // marketplace for anything, and only these hosts are ever fetched from here.
  images: {
    remotePatterns: ['**.divarcdn.com', '**.bama.ir', '**.hamrah-mechanic.com', '**.khodro45.com', '**.sheypoor.com']
      .map((hostname) => ({ protocol: 'https', hostname })),
    minimumCacheTTL: 86400,
    deviceSizes: [640, 828],
    imageSizes: [128, 260],
  },
  // Three services answer under /api. In production Caddy sends each its own
  // (Caddyfile); these say the same thing where the site runs without it, the
  // narrower paths first.
  async rewrites() {
    const to = (name, port) => process.env[name] ?? `http://127.0.0.1:${port}`;
    return [
      { source: '/api/v1/:path*', destination: `${to('NURBALA_SEARCH_URL', 8080)}/api/v1/:path*` },
      { source: '/api/auth/:path*', destination: `${to('NURBALA_AUTH_URL', 8081)}/api/auth/:path*` },
      { source: '/api/:path*', destination: `${to('NURBALA_API', 8000)}/api/:path*` },
    ];
  },
  async headers() {
    const production = process.env.NODE_ENV === 'production';
    return [{
      source: '/:path*',
      headers: production
        ? [...SECURITY_HEADERS, { key: 'Content-Security-Policy', value: CSP }]
        : SECURITY_HEADERS,
    }];
  },
};
export default nextConfig;
