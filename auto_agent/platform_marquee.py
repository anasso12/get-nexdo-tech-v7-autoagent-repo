"""Localized platform marquee. Brand marks use pinned package assets, generic categories use symbols."""
from bs4 import BeautifulSoup
# Devicon and Simple Icons are established brand-icon collections.
DEV='https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/'
SI='https://cdn.jsdelivr.net/npm/simple-icons@13.21.0/icons/'
ITEMS=[
 ('skills',None,('Skills','Compétences','المهارات'),'cap'),
 ('repos',None,('Repositories','Dépôts','المستودعات'),'layers'),
 ('github',SI+'github.svg',('GitHub','GitHub','GitHub'),'mono'),
 ('ai',None,('AI tools','Outils IA','أدوات الذكاء الاصطناعي'),'sparkles'),
 ('wordpress',DEV+'wordpress/wordpress-original.svg',('WordPress plugins','Extensions WordPress','إضافات WordPress'),'mono'),
 ('microsoft',SI+'microsoft.svg',('Microsoft','Microsoft','Microsoft'),'microsoft'),
 ('windows',DEV+'windows11/windows11-original.svg',('Windows','Windows','Windows'),''),
 ('linux',DEV+'linux/linux-original.svg',('Linux','Linux','Linux'),''),
 ('mac',SI+'macos.svg',('macOS','macOS','macOS'),'mono'),
 ('apple',SI+'appstore.svg',('iPhone / App Store','iPhone / App Store','iPhone / App Store'),'appstore'),
 ('play',SI+'googleplay.svg',('Play Store','Play Store','Play Store'),'play'),
 ('web',None,('Web apps','Applications web','تطبيقات الويب'),'globe')]
# Additional discovery brands, shown once per accessible marquee group.
ITEMS += [
 ('gitlab',SI+'gitlab.svg',('GitLab','GitLab','GitLab'),'mono'),
 ('flathub',SI+'flathub.svg',('Flathub','Flathub','Flathub'),'mono'),
 ('snapcraft',SI+'snapcraft.svg',('Snapcraft','Snapcraft','Snapcraft'),'mono'),
 ('sourceforge',SI+'sourceforge.svg',('SourceForge','SourceForge','SourceForge'),'mono'),
 ('winget','https://www.google.com/s2/favicons?domain=github.com&sz=64',('WinGet','WinGet','WinGet'),''),
 ('fdroid',SI+'fdroid.svg',('F-Droid','F-Droid','F-Droid'),'mono'),
 ('apkpure',SI+'apkpure.svg',('APKPure','APKPure','APKPure'),'mono'),
 ('appbrain','https://www.google.com/s2/favicons?domain=appbrain.com&sz=64',('AppBrain','AppBrain','AppBrain'),''),
 ('appgallery',SI+'huawei.svg',('Huawei AppGallery','Huawei AppGallery','Huawei AppGallery'),'mono'),
 ('amazon',SI+'amazon.svg',('Amazon Appstore','Amazon Appstore','Amazon Appstore'),'mono'),
 ('steam',SI+'steam.svg',('Steam','Steam','Steam'),'mono'),
 ('gog',SI+'gogdotcom.svg',('GOG','GOG','GOG'),'mono'),
 ('epic',SI+'epicgames.svg',('Epic Games','Epic Games','Epic Games'),'mono'),
 ('itch',SI+'itchdotio.svg',('itch.io','itch.io','itch.io'),'mono'),
 ('gamejolt','https://www.google.com/s2/favicons?domain=gamejolt.com&sz=64',('Game Jolt','Game Jolt','Game Jolt'),''),
 ('samsung',SI+'samsung.svg',('Samsung Store','Samsung Store','Samsung Store'),'mono'),
 ('lg',SI+'lg.svg',('LG Store','LG Store','LG Store'),'mono'),
 ('codecanyon',SI+'envato.svg',('CodeCanyon','CodeCanyon','CodeCanyon'),'mono'),
 ('woocommerce',SI+'woocommerce.svg',('WooCommerce','WooCommerce','WooCommerce'),'mono'),
 ('hf',SI+'huggingface.svg',('Hugging Face','Hugging Face','Hugging Face'),'mono'),
 ('producthunt',SI+'producthunt.svg',('Product Hunt','Product Hunt','Product Hunt'),'mono'),
 ('futurepedia','https://www.google.com/s2/favicons?domain=futurepedia.io&sz=64',('Futurepedia','Futurepedia','Futurepedia'),''),
 ('toolify','https://www.google.com/s2/favicons?domain=toolify.ai&sz=64',('Toolify','Toolify','Toolify'),''),
 ('mcp','https://www.google.com/s2/favicons?domain=modelcontextprotocol.io&sz=64',('MCP Registry','MCP Registry','MCP Registry'),''),
 ('smithery','https://www.google.com/s2/favicons?domain=smithery.ai&sz=64',('Smithery','Smithery','Smithery'),''),
 ('glama','https://www.google.com/s2/favicons?domain=glama.ai&sz=64',('Glama','Glama','Glama'),''),
 ('npm',SI+'npm.svg',('npm','npm','npm'),'mono'),
 ('chrome',SI+'googlechrome.svg',('Chrome Web Store','Chrome Web Store','Chrome Web Store'),'mono'),
 ('firefox',SI+'firefoxbrowser.svg',('Firefox Add-ons','Firefox Add-ons','Firefox Add-ons'),'mono'),
 ('edge','https://www.google.com/s2/favicons?domain=microsoftedge.microsoft.com&sz=64',('Edge Add-ons','Edge Add-ons','Edge Add-ons'),''),
 ('opera',SI+'opera.svg',('Opera Add-ons','Opera Add-ons','Opera Add-ons'),'mono'),
]
SYMBOLS={
 'cap':'<svg viewBox="0 0 32 32" fill="currentColor"><path d="M1 11 16 4l15 7-15 7L1 11zm6 5 9 4 9-4v8c-5 4-13 4-18 0zM29 13h2v12h-2z"/></svg>',
 'layers':'<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"><path d="m16 3 13 7-13 7-13-7zM3 16l13 7 13-7M3 22l13 7 13-7"/></svg>',
 'sparkles':'<svg viewBox="0 0 32 32" fill="currentColor"><path d="m12 2 3 9 9 3-9 3-3 9-3-9-9-3 9-3zM26 3l2 5 4 2-4 2-2 5-2-5-4-2 4-2zM25 20l2 4 5 2-5 2-2 4-2-4-5-2 5-2z"/></svg>',
 'globe':'<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2"><circle cx="16" cy="16" r="13"/><ellipse cx="16" cy="16" rx="6" ry="13"/><path d="M3 16h26M6 8h20M6 24h20"/></svg>',
 'microsoft':'<svg viewBox="0 0 32 32"><path fill="#f25022" d="M1 1h14v14H1z"/><path fill="#7fba00" d="M17 1h14v14H17z"/><path fill="#00a4ef" d="M1 17h14v14H1z"/><path fill="#ffb900" d="M17 17h14v14H17z"/></svg>',
 'play':'<svg viewBox="0 0 32 32"><path fill="#00d7ff" d="M4 2v28l15-14z"/><path fill="#00c853" d="m4 2 20 10-5 4z"/><path fill="#ffce00" d="m19 16 5-4 6 3q2 1 0 2l-6 3z"/><path fill="#ff3b54" d="M4 30 19 16l5 4z"/></svg>'}
def insert(soup,hero,locale):
    for old in soup.select('.nexdo-platform-marquee'):old.decompose()
    idx={'':0,'fr':1,'ar':2}[locale]
    section=soup.new_tag('section',attrs={'class':'nexdo-platform-marquee','aria-label':('App platforms and categories','Plateformes et catégories','منصات التطبيقات والفئات')[idx]})
    track=soup.new_tag('div',attrs={'class':'nexdo-platform-marquee-track'})
    section.append(track)
    for copy in range(2):
        group=soup.new_tag('ul',attrs={'class':'nexdo-platform-marquee-group'})
        if copy:group['aria-hidden']='true'
        for key,src,names,kind in ITEMS:
            li=soup.new_tag('li',attrs={'class':'nexdo-platform-marquee-item'})
            mark=soup.new_tag('span',attrs={'class':'nexdo-platform-mark mark-'+kind,'aria-hidden':'true'})
            if kind in SYMBOLS:
                mark.append(BeautifulSoup(SYMBOLS[kind],'html.parser').svg)
            else:
                img=soup.new_tag('img',attrs={'src':src,'alt':'','width':'32','height':'32','decoding':'async'})
                mark.append(img)
            li.append(mark)
            label=soup.new_tag('span',attrs={'class':'nexdo-platform-marquee-label'})
            label.string=names[idx];li.append(label);group.append(li)
        track.append(group)
    hero.insert_after(section)
