/** Canonical public origin of the marketing site, without a trailing slash. */
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "https://threecal.com").replace(/\/+$/, "");
