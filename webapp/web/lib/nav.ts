/* The site's nav, in one place.
 *
 * «آگهی فروشنده‌ها» and «ثبت آگهی» lead to the listings sellers post on نوربالا
 * itself, which need a store the deploy holder sets up (docs/SELLER_LISTINGS.md).
 * The owner chose on 2026-10-30 to keep them out of the nav until then: they
 * appear where NEXT_PUBLIC_SELLER_LISTINGS is «on» when the site is built.
 * The pages stay at their addresses and say the deployment takes no listings
 * where the store is off. A model page's section of them follows the same
 * rule: where they are not turned on, it does not ask the API at all. */

export interface NavItem { href: string; fa: string }

/** The one rule: the build shows the listings sellers post only for «on». */
export function sellerListingsOn(flag: string | undefined): boolean {
  return flag === 'on';
}

export function navItems(sellerListings: string | undefined): NavItem[] {
  const seller = sellerListingsOn(sellerListings)
    ? [{ href: '/listings', fa: 'آگهی فروشنده‌ها' }, { href: '/sell', fa: 'ثبت آگهی' }]
    : [];
  return [
    { href: '/search', fa: 'جست‌وجو' },
    // The filter page, as on Divar (the owner's choice of 2026-11-25).
    { href: '/filter', fa: 'فیلتر' },
    { href: '/models', fa: 'خودروها' },
    // Whole millions of toman, a number people hold in their heads (app/budget).
    { href: '/budget/800', fa: 'با بودجه' },
    { href: '/compare', fa: 'مقایسه' },
    { href: '/saved', fa: 'نشان‌شده‌ها' },
    ...seller,
    { href: '/how-it-works', fa: 'چطور کار می‌کند' },
    { href: '/about', fa: 'درباره‌ی ما' },
    { href: '/contact', fa: 'تماس با ما' },
  ];
}
