# NEXDO AdSense readiness
The preflight is a technical and editorial screening aid, not a guarantee of Google approval or a substitute for human review.
- Set the repository variable ADSENSE_PUBLISHER_ID to the real pub- plus 16 digits from the existing AdSense account. Run AdSense compliance preflight. It writes ads.txt and the ownership meta tag to localized homepages; never enables ad serving. Do not create a second account.
- In AdSense > Privacy & messaging create and publish a certified European regulations message (or configure another certified TCF CMP). Existing cookie consent only covers optional analytics/marketing; it is not a certified CMP. Coordinate both before enabling AdSense scripts.
- In Cloudflare Security Events find the actual blog 403 rule and adjust only the responsible false-positive rule; allow genuine verified search bots where necessary. Do not disable WAF globally or spoof Googlebot.
- In GA4 define internal traffic by known IP, then use Testing mode before activating the filter; changes cannot recover excluded data.
- In Search Console verify the domain via DNS, submit https://nexdo.tech/sitemap.xml, check Page indexing, URL Inspection, Manual actions and Security issues. A sitemap is not proof of indexation.
- Review the generated audit artifact, resolve image rights and attribution using actual commercial permissions, remove unlicensed images or substitute original/publisher-authorized assets. Origin and app license are not image permission.
- Review dynamic Hoprly offer categories and destinations through provider account and human checks across devices/regions; no automated affiliate clicks. Keep offers optional and do not enable unsolicited popups. If destination safety cannot be established, suspend the offers.
- Resolve duplicate account notices with Google and request review only after real checks pass.
- Keep 140 listings and 5 articles as maximum daily goals, never force low-value content to meet a quota. Reject repeat fields and unsupported claims; manually review flagged pages.
Official guidance: https://support.google.com/adsense/answer/7584263 ; https://support.google.com/adsense/answer/13554116 ; https://developers.google.com/search/docs/essentials/spam-policies ; https://support.google.com/analytics/answer/10104470 .
