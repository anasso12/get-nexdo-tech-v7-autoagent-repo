"""Localized public information, static footer, and opt-in tag loading."""
from pathlib import Path
import json,re,html,xml.etree.ElementTree as ET
from copy import deepcopy
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1];SITE=ROOT/'site';BASE='https://get.nexdo.tech'
LOCALES=('en','fr','ar')
CONTACT='https://nexdo.tech/contact'
PAGES={
'about':[
('About GET.NEXDO','An independent discovery directory for desktop software, mobile apps and games.','Our mission','We organize application information and link to publisher or store pages. We aim to make discovery easier. Listings may include AI-assisted summaries and optional partner links. Inclusion is not an endorsement.'),
('À propos de GET.NEXDO','Un annuaire indépendant de logiciels, applications et jeux.','Notre mission','Nous organisons les informations sur les applications et proposons des liens vers les éditeurs et boutiques. Les résumés peuvent être assistés par IA et des liens partenaires facultatifs peuvent être présents. Une fiche ne constitue pas une recommandation.'),
('حول GET.NEXDO','دليل مستقل لاكتشاف البرامج والتطبيقات والألعاب.','رسالتنا','ننظم معلومات التطبيقات ونربطها بصفحات الناشرين والمتاجر. قد نستعين بالذكاء الاصطناعي في الملخصات وقد تظهر روابط شركاء اختيارية. الإدراج لا يعني التوصية.')],
'privacy-policy':[
('Privacy policy','How GET.NEXDO handles visitor information.','Data and choices','Browsing the public catalog does not require an account. Hosting infrastructure may process IP addresses, request logs, device and browser information to deliver and protect pages. Theme and consent choices are stored locally. If you opt in, Google Tag Manager containers can load measurement or marketing tags configured by the operator. External publishers, stores and optional partner offers have separate privacy policies. Data retention depends on the relevant provider and purpose; we do not claim a fixed retention period. You may contact NEXDO about access, correction, deletion or other applicable privacy rights. Do not send passwords or sensitive files.'),
('Politique de confidentialité','Traitement des données des visiteurs de GET.NEXDO.','Données et choix','La consultation du catalogue ne nécessite pas de compte. L’hébergement peut traiter les adresses IP, journaux de requêtes et informations de navigateur et appareil pour fournir et protéger le site. Le thème et le consentement sont enregistrés localement. Après accord, les conteneurs Google Tag Manager peuvent charger des balises de mesure ou marketing configurées par l’exploitant. Les éditeurs, boutiques et partenaires externes ont leurs propres politiques. La conservation dépend du prestataire et de la finalité. Contactez NEXDO pour exercer vos droits applicables. N’envoyez pas de données sensibles.'),
('سياسة الخصوصية','كيفية التعامل مع بيانات زوار GET.NEXDO.','البيانات والخيارات','لا يتطلب تصفح الدليل حسابا. قد تعالج خدمات الاستضافة عناوين IP وسجلات الطلبات ومعلومات الجهاز والمتصفح لتقديم الموقع وحمايته. تحفظ تفضيلات المظهر والموافقة محليا. بعد الموافقة يمكن لحاويات Google Tag Manager تحميل وسوم القياس أو التسويق التي يضبطها المشغل. للناشرين والمتاجر والشركاء سياسات مستقلة. تختلف مدة الاحتفاظ بحسب المزود والغرض. تواصل مع NEXDO لممارسة حقوق الخصوصية المطبقة. لا ترسل بيانات حساسة.')],
'terms':[
('Terms of use','Conditions for using the GET.NEXDO directory.','Use of the directory','The directory provides information and links, not a license to third-party software. Follow publisher licenses and store conditions. You are responsible for checking compatibility, pricing, permissions and installer integrity. Do not misuse the site, distribute malware or disrupt services. Listings may change or contain errors. External services are outside our control; nothing here limits rights that cannot lawfully be waived. Contact us about inaccuracies or concerns.'),
('Conditions d’utilisation','Conditions d’accès à l’annuaire GET.NEXDO.','Utilisation','L’annuaire fournit des informations et des liens, pas de licence de logiciels tiers. Respectez les licences et conditions des éditeurs et boutiques. Vérifiez la compatibilité, les prix, les autorisations et les fichiers. N’utilisez pas le site à des fins malveillantes et ne perturbez pas son fonctionnement. Les fiches peuvent évoluer ou comporter des erreurs. Les services externes échappent à notre contrôle. Vos droits impératifs restent applicables.'),
('شروط الاستخدام','شروط استخدام دليل GET.NEXDO.','استخدام الدليل','يوفر الدليل معلومات وروابط وليس تراخيص لبرامج الغير. احترم تراخيص الناشرين وشروط المتاجر. تحقق من التوافق والأسعار والأذونات وسلامة الملفات. يحظر إساءة الاستخدام أو نشر البرمجيات الضارة أو تعطيل الخدمات. قد تتغير المعلومات أو تحتوي على أخطاء. لا نتحكم في الخدمات الخارجية ولا نحد من الحقوق التي لا يجوز التنازل عنها.')],
'cookie-policy':[
('Cookie policy','Manage cookies and local storage on GET.NEXDO.','Your preferences','The site stores theme and consent preferences in browser local storage. Optional Google Tag Manager containers are blocked until you choose to allow optional tags. You can reject or change this choice using Cookie preferences in the footer. Rejecting stops future loading through our consent mechanism; previously set cookies may remain until cleared in your browser. External stores and partner pages set their own cookies. Our consent control is not a claim of certified consent-platform compliance.'),
('Politique de cookies','Gérez les cookies et le stockage local sur GET.NEXDO.','Vos préférences','Le site conserve le thème et le consentement dans le stockage local du navigateur. Les conteneurs Google Tag Manager facultatifs sont bloqués avant votre accord. Refusez ou modifiez votre choix via les préférences de cookies du pied de page. Le refus empêche les chargements futurs via ce mécanisme ; les cookies déjà déposés peuvent subsister jusqu’à leur suppression dans le navigateur. Les sites externes gèrent leurs propres cookies. Ce dispositif ne constitue pas une certification.'),
('سياسة ملفات تعريف الارتباط','إدارة ملفات تعريف الارتباط والتخزين المحلي في GET.NEXDO.','تفضيلاتك','يحفظ الموقع المظهر والموافقة في التخزين المحلي. لا يتم تحميل حاويات Google Tag Manager الاختيارية قبل موافقتك. يمكنك الرفض أو تغيير الخيار عبر تفضيلات الكوكيز في التذييل. يمنع الرفض التحميل المستقبلي عبر هذه الآلية، وقد تبقى ملفات سابقة حتى تحذفها من المتصفح. للمواقع الخارجية ملفاتها الخاصة. لا تعني هذه الآلية الحصول على شهادة امتثال.')],
'disclosure':[
('Affiliate disclosure','Transparency about optional partner offers and official links.','Partner links','A platform download button can open a separate partner offer and navigate the original tab to the publisher or store. Partner participation is optional; it is not required to access official links. We may receive compensation from partners. Read external offer terms before participating. We do not claim that every app is free or that an offer is available to everyone.'),
('Divulgation d’affiliation','Transparence des offres partenaires et liens officiels.','Liens partenaires','Un bouton de téléchargement peut ouvrir une offre partenaire dans un autre onglet et diriger l’onglet initial vers l’éditeur ou la boutique. La participation est facultative et non nécessaire pour accéder au lien officiel. Nous pouvons recevoir une rémunération. Lisez les conditions des offres. Toutes les applications ne sont pas nécessairement gratuites.'),
('الإفصاح عن الشراكات','شفافية العروض الاختيارية والروابط الرسمية.','روابط الشركاء','قد يفتح زر التحميل عرض شريك في تبويب منفصل وينقل التبويب الأصلي إلى الناشر أو المتجر. المشاركة اختيارية وليست شرطا للوصول إلى الرابط الرسمي. قد نحصل على تعويض من الشركاء. راجع شروط العروض ولا نفترض أن جميع التطبيقات مجانية أو أن العروض متاحة للجميع.')],
'editorial-policy':[
('Editorial policy','How listings are selected, generated and corrected.','Selection and corrections','The catalog uses publisher and store information, including public repository releases and discovery signals. Automated selection and AI-assisted descriptions may be used. Popularity is not proof of quality or safety. We aim to link to original sources and avoid fabricated ratings. Report an incorrect description or broken link through the contact page.'),
('Politique éditoriale','Sélection, rédaction et correction des fiches.','Sélection et corrections','Le catalogue s’appuie sur les informations des éditeurs, boutiques et dépôts publics. La sélection automatisée et les résumés assistés par IA peuvent être utilisés. La popularité ne garantit ni qualité ni sécurité. Nous cherchons à proposer les sources d’origine et à éviter les notes inventées. Signalez les erreurs via la page contact.'),
('السياسة التحريرية','اختيار التطبيقات وكتابة المعلومات وتصحيحها.','الاختيار والتصحيح','يعتمد الدليل على معلومات الناشرين والمتاجر والمستودعات العامة. قد نستخدم الاختيار الآلي والملخصات بمساعدة الذكاء الاصطناعي. الشعبية لا تثبت الجودة أو الأمان. نسعى إلى ربط المصادر الأصلية وتجنب التقييمات المختلقة. أبلغ عن الأخطاء عبر صفحة التواصل.')],
'copyright':[
('Copyright & removal requests','Report copyright or trademark concerns.','Rights and notices','Application names, trademarks and artwork belong to their respective owners. They are displayed for identification, without claiming ownership or affiliation. To request review or removal, provide the listing URL, the affected work, evidence of your authority and a way to contact you. Use the contact page. We will review requests under applicable rules; this is not a representation of a registered DMCA agent.'),
('Droits d’auteur et retrait','Signalez une atteinte aux droits ou marques.','Droits et signalements','Les noms, marques et visuels appartiennent à leurs titulaires. Ils servent à identifier les applications sans prétendre à une affiliation. Pour demander un retrait, indiquez l’URL, l’œuvre concernée, votre qualité et vos coordonnées via la page contact. Les demandes sont examinées selon les règles applicables, sans prétendre à un agent DMCA enregistré.'),
('حقوق النشر وطلبات الإزالة','الإبلاغ عن انتهاكات الحقوق والعلامات.','الحقوق والإبلاغ','تعود أسماء التطبيقات والعلامات والصور لأصحابها وتعرض للتعريف دون ادعاء ملكيتها. لطلب المراجعة أو الإزالة أرسل رابط الصفحة والعمل المعني وما يثبت صفتك ووسيلة التواصل عبر صفحة الاتصال. تراجع الطلبات وفقا للقواعد المطبقة دون ادعاء وجود وكيل DMCA مسجل.')],
'disclaimer':[
('Disclaimer','Important limits of software discovery information.','Check before downloading','Listings are informational. We do not certify third-party software as secure, compatible or suitable. Check the official publisher, system requirements, license and current prices. External links may change. The 2027 download goal is an aspiration, not a measured download total.'),
('Avertissement','Limites des informations de découverte.','Vérifications','Les fiches sont informatives. Nous ne certifions pas la sécurité, la compatibilité ou l’adéquation des logiciels tiers. Vérifiez l’éditeur, la configuration, la licence et les tarifs. Les liens peuvent changer. L’objectif de téléchargements 2027 est une ambition, pas un total mesuré.'),
('إخلاء المسؤولية','حدود معلومات دليل التطبيقات.','التحقق قبل التنزيل','المعلومات للتعريف ولا نضمن أمان برامج الغير أو توافقها أو ملاءمتها. تحقق من الناشر والمتطلبات والترخيص والأسعار. قد تتغير الروابط. هدف تحميلات 2027 طموح مستقبلي وليس عددا محققا.')],
'contact':[
('Contact & report a problem','Send questions, corrections, copyright or privacy requests.','How to contact us','Use the NEXDO contact page linked below. Mention GET.NEXDO.TECH, the affected listing URL, device or browser where relevant, and a brief description. Do not send passwords or payment details.'),
('Contact et signalement','Questions, corrections, droits et confidentialité.','Nous contacter','Utilisez la page de contact NEXDO ci-dessous. Indiquez GET.NEXDO.TECH, l’URL concernée, l’appareil ou navigateur si utile et une description. N’envoyez pas de mots de passe ni de données de paiement.'),
('التواصل والإبلاغ','الأسئلة والتصحيحات وطلبات الحقوق والخصوصية.','طريقة التواصل','استخدم صفحة التواصل مع NEXDO أدناه. اذكر GET.NEXDO.TECH والرابط المعني والجهاز أو المتصفح إن لزم ووصف المشكلة. لا ترسل كلمات المرور أو بيانات الدفع.')],
'help':[
('Help center & download guide','How to find an app, download it and report a broken link.','Frequently asked questions','Choose a category or filter and open an app page. Select an official platform link that matches your device. The publisher may offer a direct installer, store page or web app; we cannot guarantee an installation. Optional partner offers can open separately. If a link fails, report the app page URL through Contact. If an app is paid, its publisher sets the price.'),
('Aide et guide de téléchargement','Trouver, télécharger et signaler une application.','Questions fréquentes','Choisissez une catégorie ou un filtre puis ouvrez une fiche. Sélectionnez le lien officiel de votre plateforme. L’éditeur peut proposer un installateur, une boutique ou une application web ; nous ne garantissons pas l’installation. Une offre partenaire facultative peut s’ouvrir séparément. Signalez un lien cassé via Contact. Les prix dépendent de l’éditeur.'),
('مركز المساعدة ودليل التنزيل','كيفية العثور على التطبيقات وتنزيلها والإبلاغ عن الروابط.','أسئلة شائعة','اختر الفئة أو الفلتر وافتح صفحة التطبيق. اختر الرابط الرسمي لمنصتك. قد يوفر الناشر ملف تثبيت أو متجر أو تطبيق ويب ولا نضمن اكتمال التثبيت. قد يفتح عرض شريك اختياري بشكل منفصل. أبلغ عن الروابط المعطلة عبر التواصل. يحدد الناشر الأسعار.')]
}
def path(lang,slug):return ('/' +lang if lang!='en' else '')+'/'+slug+'.html'
def esc(x):return html.escape(x,quote=True)
def prepare():
    for slug,items in PAGES.items():
        for i,lang in enumerate(LOCALES):
            title,desc,heading,body=items[i];prefix='' if lang=='en' else '/'+lang
            alternatives=''.join(f'<link rel="alternate" hreflang="{l}" href="{BASE+path(l,slug)}">' for l in LOCALES)+f'<link rel="alternate" hreflang="x-default" href="{BASE+path("en",slug)}">'
            langs=''.join(f'<a lang="{l}" href="{path(l,slug)}">{l.upper()}</a>' for l in LOCALES)
            links=f'<a href="{prefix}/contact.html">{esc(PAGES["contact"][i][0])}</a>' if slug!='contact' else f'<a href="{CONTACT}">NEXDO — Contact</a>'
            page=f'<!doctype html><html lang="{lang}" dir="{"rtl" if lang=="ar" else "ltr"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} | GET.NEXDO</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{BASE+path(lang,slug)}">{alternatives}<link rel="stylesheet" href="/assets/site.css"><link rel="icon" href="/assets/favicon.svg"></head><body><header class="header"><nav class="wrap nav"><a class="brand" href="{prefix}/"><span class="brand-word">GET<span class="brand-hot">.NEXDO</span><small>.TECH</small></span></a><div class="navlinks"></div><div class="lang-switch">{langs}</div></nav></header><main class="wrap legal nexdo-policy" id="main"><h1>{esc(title)}</h1><p>{esc(desc)}</p><h2>{esc(heading)}</h2><p>{esc(body)}</p><p>{links}</p></main><footer class="footer"></footer><script defer src="/assets/mobile-nav.js"></script><script defer src="/assets/download-gate.js"></script></body></html>'
            p=SITE/path(lang,slug).strip('/');p.parent.mkdir(exist_ok=True,parents=True);p.write_text(page,encoding='utf-8')
HOME_FAQ_EXTRA = [
  [
    [
      "How do I download an app?",
      "Open its listing and choose the official link for your device. The publisher or store handles the download."
    ],
    [
      "Do I need an account to browse?",
      "No. You can browse the public directory without creating an account. A third-party app may require its own account."
    ],
    [
      "How often are new apps added?",
      "The directory is updated as new listings are published. Featured Downloads shows recent additions."
    ],
    [
      "Are apps checked for compatibility?",
      "Listings provide platform information when available. Always confirm current system requirements with the publisher."
    ],
    [
      "How can I report a broken link?",
      "Use the Contact page and include the affected app URL and a short description of the issue."
    ],
    [
      "How do I manage cookies?",
      "Open Cookie preferences in the footer to allow or reject optional measurement and marketing tags."
    ]
  ],
  [
    [
      "Comment télécharger une application ?",
      "Ouvrez sa fiche et choisissez le lien officiel adapté à votre appareil. Le téléchargement est géré par l’éditeur ou la boutique."
    ],
    [
      "Un compte est-il nécessaire pour consulter le site ?",
      "Non. L’annuaire public est accessible sans compte. Une application tierce peut exiger son propre compte."
    ],
    [
      "À quelle fréquence ajoutez-vous des applications ?",
      "L’annuaire est actualisé lors de nouvelles publications. La sélection présente les ajouts récents."
    ],
    [
      "La compatibilité est-elle vérifiée ?",
      "Les fiches indiquent les plateformes lorsque ces informations sont disponibles. Vérifiez les exigences actuelles auprès de l’éditeur."
    ],
    [
      "Comment signaler un lien cassé ?",
      "Utilisez la page Contact et indiquez l’URL de la fiche concernée et une brève description du problème."
    ],
    [
      "Comment gérer les cookies ?",
      "Ouvrez les préférences de cookies dans le pied de page pour autoriser ou refuser les balises facultatives."
    ]
  ],
  [
    [
      "كيف أنزّل تطبيقا؟",
      "افتح صفحة التطبيق واختر الرابط الرسمي المناسب لجهازك. يتولى الناشر أو المتجر عملية التنزيل."
    ],
    [
      "هل أحتاج إلى حساب لتصفح الموقع؟",
      "لا. يمكنك تصفح الدليل العام دون حساب. قد يتطلب تطبيق خارجي حسابا خاصا به."
    ],
    [
      "متى تتم إضافة تطبيقات جديدة؟",
      "يتم تحديث الدليل عند نشر صفحات جديدة. يعرض قسم التطبيقات المختارة أحدث الإضافات."
    ],
    [
      "هل يتم التحقق من توافق التطبيقات؟",
      "نعرض معلومات المنصات عند توفرها. تحقق من متطلبات النظام الحالية لدى الناشر."
    ],
    [
      "كيف أبلغ عن رابط معطل؟",
      "استخدم صفحة التواصل وأرسل رابط التطبيق ووصفا مختصرا للمشكلة."
    ],
    [
      "كيف أدير تفضيلات الكوكيز؟",
      "افتح تفضيلات الكوكيز في التذييل للسماح بوسوم القياس والتسويق الاختيارية أو رفضها."
    ]
  ]
]

def enhance_home_faq(soup,faq,i):
    existing=faq.select_one('.nexdo-faq-grid')
    if existing:
        original=existing.find_all('details',recursive=False)[:3]
    else:
        original=faq.find_all('details',recursive=False)[:3]
    if len(original)!=3:raise RuntimeError('Expected three original homepage FAQs')
    grid=soup.new_tag('div',attrs={'class':'nexdo-faq-grid'})
    for item in original:grid.append(item.extract())
    if existing:existing.decompose()
    for question,answer in HOME_FAQ_EXTRA[i]:
        item=soup.new_tag('details');title=soup.new_tag('summary');title.string=question
        body=soup.new_tag('p');body.string=answer;item.append(title);item.append(body);grid.append(item)
    faq.append(grid)

TOPBAR_MESSAGES={
'en':('Discover new apps every day','Official developer & store links','PC software, mobile apps & games'),
'fr':('De nouvelles apps chaque jour','Liens officiels des éditeurs','Logiciels PC, apps mobiles et jeux'),
'ar':('اكتشف تطبيقات جديدة كل يوم','روابط رسمية للناشرين والمتاجر','برامج الكمبيوتر وتطبيقات وألعاب')}
TOPBAR_SOCIAL=(
('Facebook','https://www.facebook.com/sharer/sharer.php?u=https%3A%2F%2Fget.nexdo.tech%2F','M14 8h3V4h-3c-3 0-5 2-5 5v3H6v4h3v8h4v-8h4l1-4h-5V9c0-1 .3-1 1-1z'),
('X','https://twitter.com/intent/tweet?url=https%3A%2F%2Fget.nexdo.tech%2F&text=GET.NEXDO.TECH','M18.9 2H22l-6.8 7.8L23.2 22h-6.3l-4.9-7.4L5.5 22H2.3l7.3-8.4L1.8 2h6.5l4.4 6.8L18.9 2ZM17.8 20h1.7L7.4 4H5.5l12.3 16Z'),
('WhatsApp','https://wa.me/?text=GET.NEXDO.TECH%20https%3A%2F%2Fget.nexdo.tech%2F','M12 2a10 10 0 0 0-8.7 14.9L2 22l5.3-1.3A10 10 0 1 0 12 2zm0 2a8 8 0 0 1 0 16 8 8 0 0 1-4.2-1.2l-.4-.2-2.6.7.7-2.5-.3-.4A8 8 0 0 1 12 4zm-3.2 3.1c-.3 0-.6.1-.9.4-.5.6-.8 1.2-.8 2 0 1.5 1.1 3 2.5 4.3 1.4 1.3 3.2 2.4 4.7 2.8 1 .2 2-.3 2.5-1 .3-.5.4-1 .3-1.2-.2-.2-1.8-1-2.1-1.1-.3-.1-.5-.1-.7.2l-.8.9c-.2.2-.4.2-.7 0-1.5-.7-2.6-1.8-3.3-3-.2-.3-.2-.5 0-.7l.6-.7c.2-.2.2-.4.1-.6l-.9-2.1c-.1-.3-.3-.3-.5-.3z'))
def build_social_topbar(soup,header,lang):
    for old in soup.select('body > .nexdo-social-topbar'):old.decompose()
    bar=soup.new_tag('div',attrs={'class':'nexdo-social-topbar'})
    inner=soup.new_tag('div',attrs={'class':'wrap nexdo-social-topbar-inner','dir':'ltr'})
    ticker=soup.new_tag('div',attrs={'class':'nexdo-topbar-ticker','dir':'rtl' if lang=='ar' else 'ltr'})
    for i,message in enumerate(TOPBAR_MESSAGES[lang]):
        span=soup.new_tag('span',attrs={'class':'nexdo-topbar-message','data-index':str(i)})
        span.string=message;ticker.append(span)
    group=soup.new_tag('div',attrs={'class':'nexdo-topbar-controls'})
    pause=soup.new_tag('button',attrs={'class':'nexdo-topbar-pause','type':'button','aria-pressed':'false','aria-label':{'en':'Pause announcements','fr':'Mettre les annonces en pause','ar':'إيقاف حركة الإعلانات'}[lang]})
    pause.string='Ⅱ';group.append(pause)
    for name,url,path_data in TOPBAR_SOCIAL:
        label={'en':'Share on ','fr':'Partager sur ','ar':'مشاركة على '}[lang]+name
        a=soup.new_tag('a',attrs={'class':'nexdo-social-icon','href':url,'target':'_blank','rel':'noopener noreferrer','aria-label':label,'title':label})
        svg=soup.new_tag('svg',attrs={'viewBox':'0 0 24 24','aria-hidden':'true','focusable':'false','xmlns':'http://www.w3.org/2000/svg'})
        svg.append(soup.new_tag('path',attrs={'d':path_data,'fill':'currentColor'}));a.append(svg);group.append(a)
    inner.append(ticker);inner.append(group);bar.append(inner);header.insert_before(bar)

def finish():
    from normalize_site import inject_gtm
    for p in SITE.rglob('*.html'):
        soup=BeautifulSoup(inject_gtm(p.read_text(encoding='utf-8')),'html.parser')
        lang=soup.html.get('lang','en') if soup.html else 'en';lang=lang if lang in LOCALES else 'en';i=LOCALES.index(lang);prefix='' if lang=='en' else '/'+lang
        # Preserve the container references for audits but prevent automatic network requests.
        for script in soup.select('script[src*="googletagmanager.com/gtm.js"]'):
            script['type']='text/plain';script['data-nexdo-consent-tag']='1'
        if soup.body and not soup.select_one('script[src="/assets/consent.js"]'):
            s=soup.new_tag('script',attrs={'src':'/assets/consent.js','defer':''});soup.body.append(s)
        # Original announcement remains between header and hero; independent top bar.
        header=soup.select_one('header.header')
        announcement=soup.select_one('body > .announce')
        if header and announcement:
            if header.find_next_sibling() is not announcement:
                header.insert_after(announcement.extract())
            if not announcement.select_one('.nexdo-announce-copy'):
                copy=soup.new_tag('span',attrs={'class':'nexdo-announce-copy'})
                for child in list(announcement.contents):copy.append(child.extract())
                announcement.append(copy)
        if header and p.name!='locker.html':
            build_social_topbar(soup,header,lang)
        footer=soup.select_one('footer')
        if footer and p.name!='locker.html':
            footer.clear();footer['class']=['footer','nexdo-pro-footer']
            outer=soup.new_tag('div',attrs={'class':'wrap nexdo-footer-layout'});footer.append(outer)
            brand=soup.new_tag('div',attrs={'class':'nexdo-footer-brand'});outer.append(brand)
            original=soup.select_one('header .brand')
            if original:
                a=deepcopy(original)
                a['href']=prefix+'/'
                a['class']=list(dict.fromkeys(a.get('class',[])+['nexdo-footer-logo']))
                a.attrs.pop('id',None)
            else:
                a=soup.new_tag('a',href=prefix+'/',attrs={'class':'brand nexdo-footer-logo'})
                a.append(BeautifulSoup('<span class="brand-word">GET<span class="brand-hot">.NEXDO</span><small>.TECH</small></span>','html.parser').span)
            brand.append(a)
            if p.relative_to(SITE).as_posix() in ('index.html','fr/index.html','ar/index.html'):
                faq=soup.select_one('main section.faq, section.nexdo-prefooter-faq')
                if faq:
                    faq['class']=list(dict.fromkeys(faq.get('class',[])+['nexdo-prefooter-faq']))
                    enhance_home_faq(soup,faq,i)
                    footer.insert_before(faq.extract())
            d=soup.new_tag('p');d.string=PAGES['about'][i][1];brand.append(d)
            groups=[
             (('Explore','Explorer','استكشف')[i],[(prefix+'/mobile/',('Mobile Apps','Applications mobiles','تطبيقات الهاتف')[i]),(prefix+'/games/',('Games','Jeux','الألعاب')[i]),(prefix+'/#library',('PC Software','Logiciels PC','برامج الكمبيوتر')[i]),(prefix+'/latest/',('Latest Apps','Nouveautés','أحدث التطبيقات')[i])]),
             (('Company & help','Entreprise et aide','الموقع والمساعدة')[i],[(path(lang,k),PAGES[k][i][0]) for k in ('about','help','contact','editorial-policy')]),
             (('Legal & transparency','Mentions et transparence','القانون والشفافية')[i],[(path(lang,k),PAGES[k][i][0]) for k in ('privacy-policy','terms','cookie-policy','disclosure','copyright','disclaimer')])]
            for title,links in groups:
                nav=soup.new_tag('nav',attrs={'aria-label':title});outer.append(nav);h=soup.new_tag('h2');h.string=title;nav.append(h)
                for url,label in links:
                    a=soup.new_tag('a',href=url);a.string=label;nav.append(a)
            bottom=soup.new_tag('div',attrs={'class':'wrap nexdo-footer-bottom'});footer.append(bottom)
            year=soup.new_tag('span',attrs={'data-nexdo-year':''});year.string='© 2026 GET.NEXDO.TECH';bottom.append(year)
            pref=soup.new_tag('button',attrs={'type':'button','data-nexdo-cookie-preferences':''});pref.string=('Cookie preferences','Préférences de cookies','تفضيلات الكوكيز')[i];bottom.append(pref)
        p.write_text(str(soup),encoding='utf-8')
    ns='http://www.sitemaps.org/schemas/sitemap/0.9';xhtml='http://www.w3.org/1999/xhtml';ET.register_namespace('',ns);ET.register_namespace('xhtml',xhtml)
    sp=SITE/'sitemap.xml';tree=ET.parse(sp);root=tree.getroot();q=lambda n:'{'+ns+'}'+n
    existing={e.findtext(q('loc')):e for e in root.findall(q('url'))}
    for slug in PAGES:
        for lang in LOCALES:
            url=BASE+path(lang,slug)
            if url not in existing:
                node=ET.SubElement(root,q('url'));ET.SubElement(node,q('loc')).text=url
            else:node=existing[url]
            for a in list(node.findall('{'+xhtml+'}link')):node.remove(a)
            for l in LOCALES:ET.SubElement(node,'{'+xhtml+'}link',{'rel':'alternate','hreflang':l,'href':BASE+path(l,slug)})
            ET.SubElement(node,'{'+xhtml+'}link',{'rel':'alternate','hreflang':'x-default','href':BASE+path('en',slug)})
    tree.write(sp,encoding='utf-8',xml_declaration=True)
