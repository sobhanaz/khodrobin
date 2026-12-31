/* Where the site answers, for what has to be a whole address: the sitemap, the
   structured data, the picture a shared link shows. Read when a page is drawn, so
   a new domain is a setting and not a build. */
export const siteUrl = (): string => (process.env.PUBLIC_BASE_URL || 'https://khodrobin.noxioai.com').replace(/\/$/, '');
