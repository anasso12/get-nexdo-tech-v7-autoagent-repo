"""Prior public-source review (2026-12-01): evidence leads, not grants."""
from urllib.parse import urlsplit

APPLE=('conditional_platform_permission','https://developer.apple.com/library/archive/documentation/AudioVideo/Conceptual/iTuneSearchAPI/index.html','','Apple Search API conditional promotional permission for API-provided app icons.','Verify exact API provenance, same-app promotional context, Apple-approved badge linking directly to listing, no unrelated promotion; remove on request.')
WP=('directory_policy_evidence','https://developer.wordpress.org/plugins/wordpress-org/detailed-plugin-guidelines/','https://developer.wordpress.org/plugins/wordpress-org/plugin-assets/','WordPress.org requires directory-hosted images to be GPL or GPL-compatible.','Confirm exact asset/revision license, rights holder, notices and separate trademark terms.')
DEV=('project_license_only','https://github.com/devicons/devicon','','Project MIT license; brand marks remain property of their owners.','Confirm pinned version and exact icon origin; preserve MIT notice and follow brand terms.')
SIMPLE=('project_license_only','https://github.com/simple-icons/simple-icons/blob/develop/DISCLAIMER.md','https://github.com/simple-icons/simple-icons/blob/develop/LICENSE.md','Project CC0; individual brand icons are not necessarily CC0.','Check exact icon metadata/version and brand-specific guidelines; no automatic logo license.')
EXACT={
'https://raw.githubusercontent.com/ClickHouse/ClickHouse/master/docs/img/logo.png':('rightsholder_policy_restrictions','https://clickhouse.com/legal/trademark-policy','','Software copyright license excludes trademark/logo permission; trademark restrictions apply.','Confirm editorial use or seek clarification from trademarks@clickhouse.com; do not imply endorsement or modify logo.'),
'https://raw.githubusercontent.com/JannisX11/blockbench/master/icon.png':('conditional_rightsholder_permission','https://www.blockbench.net/wiki/blockbench/logos/','','Official policy permits logo use for credit or links to Blockbench.','Confirm exact logo and placement, link or credit, no implied affiliation; check copyright scope.'),
'https://raw.githubusercontent.com/pbek/QOwnNotes/main/icons/icon.png':('project_license_only','https://www.qownnotes.org/getting-started/overview.html','','Software is GPL-licensed.','Verify exact icon copyright/license, exclusions and trademarks.'),
'https://upload.wikimedia.org/wikipedia/commons/6/64/VLC_Media_Player_main_window_in_Windows_8.PNG':('exact_asset_record_incomplete','https://commons.wikimedia.org/wiki/File:VLC_Media_Player_main_window_in_Windows_8.PNG','https://commons.wikimedia.org/wiki/Commons:Deletion_requests/File:VLC_Media_Player_main_window_in_Windows_8.PNG','Prior search extract indicated GPL; full record, deletion outcome and attribution unverified.','Retrieve full file record and verify authorship, specific license and third-party content.'),
'https://upload.wikimedia.org/wikipedia/commons/8/85/Wcubuntu24041ltsenusobs20241102.png':('exact_asset_published_license','https://commons.wikimedia.org/wiki/File:Wcubuntu24041ltsenusobs20241102.png','','OnionBulb, 2024-11-02; prior record indicates OBS GPL-2.0-or-later; Ubuntu Unity GPL-3.0 and LGPL-3.0.','Retain required notices and satisfy license obligations; check independently copyrighted material in screenshot.')}
def source_lead(url):
    u=urlsplit(url)
    host=(u.hostname or '').lower()
    info=EXACT.get(url)
    if not info:
        if host.endswith('.mzstatic.com'):info=APPLE
        elif host=='ps.w.org':info=WP
        elif host=='cdn.jsdelivr.net' and u.path.startswith('/gh/devicons/devicon@'):info=DEV
        elif host=='cdn.simpleicons.org' or (host=='cdn.jsdelivr.net' and ('/simple-icons/' in u.path or '/simple-icons@' in u.path)):info=SIMPLE
    if not info:return {}
    level,primary,secondary,description,conditions=info
    result={'evidence_level':level,'official_evidence_url':primary,'official_secondary_reference':secondary,'verified_policy_or_license':description,'conditions_remaining':conditions,'evidence_checked_on':'2026-12-01','scope':'Prior source-policy or exact-file review; new assets need individual validation','final_clearance':'pending'}
    if url.endswith('/8/85/Wcubuntu24041ltsenusobs20241102.png'):
        result.update(license='OBS Studio GPL-2.0-or-later; Unity GPL-3.0 and LGPL-3.0',attribution='OnionBulb — Wikimedia Commons, 2024-11-02')
    if info==DEV and '/archlinux/' in u.path:
        result['official_secondary_reference']='https://archlinux.org/art/'
    if info==DEV and '/firefox/' in u.path:
        result['official_secondary_reference']='https://www.mozilla.org/en-US/foundation/trademarks/policy/'
    return result
