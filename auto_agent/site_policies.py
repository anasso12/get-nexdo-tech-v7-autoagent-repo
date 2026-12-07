"""Localized public information, static footer, and opt-in tag loading."""
from pathlib import Path
import json,re,html,xml.etree.ElementTree as ET
from urllib.parse import urljoin,urlparse
from copy import deepcopy
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1];SITE=ROOT/'site';BASE='https://nexdo.tech'
LOCALES=('en','fr','ar')
CONTACT='mailto:contact@nexdo.tech'
PAGES={
'about':[
('About NEXDO','An independent discovery directory for desktop software, mobile apps and games.','Our mission','We organize application information and link to publisher or store pages. We aim to make discovery easier. Listings may include AI-assisted summaries and optional partner links. Inclusion is not an endorsement.'),
('À propos de NEXDO','Un annuaire indépendant de logiciels, applications et jeux.','Notre mission','Nous organisons les informations sur les applications et proposons des liens vers les éditeurs et boutiques. Les résumés peuvent être assistés par IA et des liens partenaires facultatifs peuvent être présents. Une fiche ne constitue pas une recommandation.'),
('حول NEXDO','دليل مستقل لاكتشاف البرامج والتطبيقات والألعاب.','رسالتنا','ننظم معلومات التطبيقات ونربطها بصفحات الناشرين والمتاجر. قد نستعين بالذكاء الاصطناعي في الملخصات وقد تظهر روابط شركاء اختيارية. الإدراج لا يعني التوصية.')],
'privacy-policy':[
('Privacy policy','How NEXDO handles visitor information.','Data and choices','Browsing the public catalog does not require an account. Hosting infrastructure may process IP addresses, request logs, device and browser information to deliver and protect pages. Theme and consent choices are stored locally. If you opt in, Google Tag Manager containers and the Meta Pixel may load for measurement or marketing. The Meta Pixel records PageView events and may send page URLs, browser and device information, IP addresses and cookie identifiers to Meta for advertising measurement. See Meta’s privacy policy at facebook.com/privacy/policy. External publishers, stores and optional partner offers have separate privacy policies. Data retention depends on the relevant provider and purpose; we do not claim a fixed retention period. You may contact NEXDO about access, correction, deletion or other applicable privacy rights. Do not send passwords or sensitive files.'),
('Politique de confidentialité','Traitement des données des visiteurs de NEXDO.','Données et choix','La consultation du catalogue ne nécessite pas de compte. L’hébergement peut traiter les adresses IP, journaux de requêtes et informations de navigateur et appareil pour fournir et protéger le site. Le thème et le consentement sont enregistrés localement. Après accord, Google Tag Manager et le pixel Meta peuvent être chargés à des fins de mesure ou de marketing. Le pixel Meta enregistre les consultations de pages et peut transmettre à Meta les URL, informations de navigateur et d’appareil, adresses IP et identifiants de cookies pour la mesure publicitaire. Voir facebook.com/privacy/policy. Les éditeurs, boutiques et partenaires externes ont leurs propres politiques. La conservation dépend du prestataire et de la finalité. Contactez NEXDO pour exercer vos droits applicables. N’envoyez pas de données sensibles.'),
('سياسة الخصوصية','كيفية التعامل مع بيانات زوار NEXDO.','البيانات والخيارات','لا يتطلب تصفح الدليل حسابا. قد تعالج خدمات الاستضافة عناوين IP وسجلات الطلبات ومعلومات الجهاز والمتصفح لتقديم الموقع وحمايته. تحفظ تفضيلات المظهر والموافقة محليا. بعد الموافقة يمكن تحميل Google Tag Manager وبكسل Meta للقياس والتسويق. يسجل بكسل Meta مشاهدات الصفحات وقد يرسل عناوين الصفحات ومعلومات المتصفح والجهاز وعناوين IP ومعرّفات الكوكيز إلى Meta لقياس الإعلانات. راجع facebook.com/privacy/policy. للناشرين والمتاجر والشركاء سياسات مستقلة. تختلف مدة الاحتفاظ بحسب المزود والغرض. تواصل مع NEXDO لممارسة حقوق الخصوصية المطبقة. لا ترسل بيانات حساسة.')],
'terms':[
('Terms of use','Conditions for using the NEXDO directory.','Use of the directory','The directory provides information and links, not a license to third-party software. Follow publisher licenses and store conditions. You are responsible for checking compatibility, pricing, permissions and installer integrity. Do not misuse the site, distribute malware or disrupt services. Listings may change or contain errors. External services are outside our control; nothing here limits rights that cannot lawfully be waived. Contact us about inaccuracies or concerns.'),
('Conditions d’utilisation','Conditions d’accès à l’annuaire NEXDO.','Utilisation','L’annuaire fournit des informations et des liens, pas de licence de logiciels tiers. Respectez les licences et conditions des éditeurs et boutiques. Vérifiez la compatibilité, les prix, les autorisations et les fichiers. N’utilisez pas le site à des fins malveillantes et ne perturbez pas son fonctionnement. Les fiches peuvent évoluer ou comporter des erreurs. Les services externes échappent à notre contrôle. Vos droits impératifs restent applicables.'),
('شروط الاستخدام','شروط استخدام دليل NEXDO.','استخدام الدليل','يوفر الدليل معلومات وروابط وليس تراخيص لبرامج الغير. احترم تراخيص الناشرين وشروط المتاجر. تحقق من التوافق والأسعار والأذونات وسلامة الملفات. يحظر إساءة الاستخدام أو نشر البرمجيات الضارة أو تعطيل الخدمات. قد تتغير المعلومات أو تحتوي على أخطاء. لا نتحكم في الخدمات الخارجية ولا نحد من الحقوق التي لا يجوز التنازل عنها.')],
'cookie-policy':[
('Cookie policy','Manage cookies and local storage on NEXDO.','Your preferences','The site stores theme and consent preferences in browser local storage. Optional Google Tag Manager containers and Meta Pixel are blocked until you choose to allow optional tags. You can reject or change this choice using Cookie preferences in the footer. Rejecting stops future loading through our consent mechanism; previously set cookies may remain until cleared in your browser. External stores and partner pages set their own cookies. Our consent control is not a claim of certified consent-platform compliance.'),
('Politique de cookies','Gérez les cookies et le stockage local sur NEXDO.','Vos préférences','Le site conserve le thème et le consentement dans le stockage local du navigateur. Les conteneurs Google Tag Manager et le pixel Meta facultatifs sont bloqués avant votre accord. Refusez ou modifiez votre choix via les préférences de cookies du pied de page. Le refus empêche les chargements futurs via ce mécanisme ; les cookies déjà déposés peuvent subsister jusqu’à leur suppression dans le navigateur. Les sites externes gèrent leurs propres cookies. Ce dispositif ne constitue pas une certification.'),
('سياسة ملفات تعريف الارتباط','إدارة ملفات تعريف الارتباط والتخزين المحلي في NEXDO.','تفضيلاتك','يحفظ الموقع المظهر والموافقة في التخزين المحلي. لا يتم تحميل حاويات Google Tag Manager وبكسل Meta الاختياري قبل موافقتك. يمكنك الرفض أو تغيير الخيار عبر تفضيلات الكوكيز في التذييل. يمنع الرفض التحميل المستقبلي عبر هذه الآلية، وقد تبقى ملفات سابقة حتى تحذفها من المتصفح. للمواقع الخارجية ملفاتها الخاصة. لا تعني هذه الآلية الحصول على شهادة امتثال.')],
'disclosure':[
('Affiliate disclosure','Transparency about optional partner offers and official links.','Partner links','Official download buttons link directly to the publisher or store. Sponsored offers open separately only when you choose the dedicated offer link. Partner participation is optional; it is not required to access official links. We may receive compensation from partners. Read external offer terms before participating. We do not claim that every app is free or that an offer is available to everyone.'),
('Divulgation d’affiliation','Transparence des offres partenaires et liens officiels.','Liens partenaires','Les boutons de téléchargement mènent directement à l’éditeur ou à la boutique. Les offres sponsorisées s’ouvrent séparément uniquement lorsque vous choisissez leur lien dédié. La participation est facultative et non nécessaire pour accéder au lien officiel. Nous pouvons recevoir une rémunération. Lisez les conditions des offres. Toutes les applications ne sont pas nécessairement gratuites.'),
('الإفصاح عن الشراكات','شفافية العروض الاختيارية والروابط الرسمية.','روابط الشركاء','تؤدي أزرار التحميل مباشرة إلى الناشر أو المتجر. تُفتح عروض الشركاء الممولة في تبويب منفصل فقط عند اختيار رابط العرض المخصص. المشاركة اختيارية وليست شرطا للوصول إلى الرابط الرسمي. قد نحصل على تعويض من الشركاء. راجع شروط العروض ولا نفترض أن جميع التطبيقات مجانية أو أن العروض متاحة للجميع.')],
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
('Contact & report a problem','Send questions, corrections, copyright or privacy requests.','How to contact us','Email contact@nexdo.tech using the link below. Mention NEXDO.TECH, the affected listing URL, device or browser where relevant, and a brief description. Do not send passwords or payment details.'),
('Contact et signalement','Questions, corrections, droits et confidentialité.','Nous contacter','Écrivez à contact@nexdo.tech via le lien ci-dessous. Indiquez NEXDO.TECH, l’URL concernée, l’appareil ou navigateur si utile et une description. N’envoyez pas de mots de passe ni de données de paiement.'),
('التواصل والإبلاغ','الأسئلة والتصحيحات وطلبات الحقوق والخصوصية.','طريقة التواصل','راسلنا على contact@nexdo.tech عبر الرابط أدناه. اذكر NEXDO.TECH والرابط المعني والجهاز أو المتصفح إن لزم ووصف المشكلة. لا ترسل كلمات المرور أو بيانات الدفع.')],
'help':[
('Help center & download guide','How to find an app, download it and report a broken link.','Frequently asked questions','Choose a category or filter and open an app page. Select an official platform link that matches your device. The publisher may offer a direct installer, store page or web app; we cannot guarantee an installation. Optional partner offers open separately only when you choose their dedicated link. If a link fails, report the app page URL through Contact. If an app is paid, its publisher sets the price.'),
('Aide et guide de téléchargement','Trouver, télécharger et signaler une application.','Questions fréquentes','Choisissez une catégorie ou un filtre puis ouvrez une fiche. Sélectionnez le lien officiel de votre plateforme. L’éditeur peut proposer un installateur, une boutique ou une application web ; nous ne garantissons pas l’installation. Les offres partenaires facultatives s’ouvrent séparément uniquement sur clic de leur lien dédié. Signalez un lien cassé via Contact. Les prix dépendent de l’éditeur.'),
('مركز المساعدة ودليل التنزيل','كيفية العثور على التطبيقات وتنزيلها والإبلاغ عن الروابط.','أسئلة شائعة','اختر الفئة أو الفلتر وافتح صفحة التطبيق. اختر الرابط الرسمي لمنصتك. قد يوفر الناشر ملف تثبيت أو متجر أو تطبيق ويب ولا نضمن اكتمال التثبيت. تُفتح عروض الشركاء الاختيارية بشكل منفصل فقط عند الضغط على رابطها المخصص. أبلغ عن الروابط المعطلة عبر التواصل. يحدد الناشر الأسعار.')]
}
def path(lang,slug):return ('/' +lang if lang!='en' else '')+'/'+slug+'.html'
def esc(x):return html.escape(x,quote=True)
POLICY_EXTRA = {
  "about": [
    [
      "What you can find",
      "Browse PC tools, mobile apps and games by category. Listings bring together platform information and links to original sources; compare requirements and prices before choosing."
    ],
    [
      "Ce que vous trouverez",
      "Parcourez les logiciels PC, applications mobiles et jeux par catégorie. Comparez les plateformes, les exigences et les tarifs à partir des sources officielles."
    ],
    [
      "ماذا ستجد",
      "تصفح برامج الكمبيوتر وتطبيقات الهاتف والألعاب حسب الفئة. قارن المنصات والمتطلبات والأسعار بالرجوع إلى المصادر الرسمية."
    ]
  ],
  "help": [
    [
      "Before installing",
      "Check the publisher name, supported operating system, permissions and license. On the official store or developer site, follow its instructions. Sponsored offers open only when you choose a clearly labeled offer link."
    ],
    [
      "Avant l’installation",
      "Vérifiez l’éditeur, le système compatible, les autorisations et la licence. Suivez les instructions de la boutique ou du développeur. Les offres sponsorisées ne s’ouvrent que si vous choisissez leur lien dédié."
    ],
    [
      "قبل التثبيت",
      "تحقق من الناشر ونظام التشغيل والأذونات والترخيص. اتبع إرشادات المتجر أو المطور. تُفتح عروض الشركاء الممولة فقط عند اختيار رابط العرض المخصص."
    ]
  ],
  "contact": [
    [
      "What to include",
      "For a broken link, include the listing URL and the platform selected. For a correction, describe the inaccurate detail and provide an official source if possible. For a privacy request, state the right you wish to exercise; avoid sending unnecessary personal data."
    ],
    [
      "Informations à fournir",
      "Pour un lien cassé, indiquez l’URL et la plateforme. Pour une correction, précisez l’erreur et une source officielle si possible. Pour une demande de confidentialité, précisez votre droit sans transmettre de données inutiles."
    ],
    [
      "المعلومات المطلوبة",
      "للإبلاغ عن رابط معطل أرسل رابط الصفحة والمنصة. للتصحيح حدد الخطأ وأرفق مصدرا رسميا إن أمكن. لطلبات الخصوصية حدد الحق المطلوب دون إرسال بيانات شخصية غير ضرورية."
    ]
  ],
  "editorial-policy": [
    [
      "Sources and limitations",
      "Listings may be generated automatically using public publisher information. A listing is not proof of hands-on testing or an endorsement. Where available, consult the original source for release dates, supported platforms and current pricing. Corrections can be submitted by email."
    ],
    [
      "Sources et limites",
      "Les fiches peuvent être générées automatiquement à partir de sources publiques des éditeurs. Elles ne prouvent ni un test pratique ni une recommandation. Consultez les sources originales pour les versions, plateformes et prix. Les corrections peuvent être envoyées par courriel."
    ],
    [
      "المصادر والحدود",
      "قد تُنشأ الصفحات آليا من معلومات الناشرين العامة. لا يعني الإدراج إجراء اختبار عملي أو توصية. راجع المصدر الأصلي للإصدارات والمنصات والأسعار وأرسل التصحيحات بالبريد."
    ]
  ],
  "privacy-policy": [
    [
      "Advertising and third-party data",
      "If advertising services such as Google AdSense are enabled, third parties may use cookies, web beacons, IP addresses and other identifiers to serve or measure ads, subject to applicable consent requirements. Google explains its use of partner-site data at policies.google.com/technologies/partner-sites. You can use cookie preferences and contact us about applicable privacy rights."
    ],
    [
      "Publicité et données de tiers",
      "Si des services publicitaires comme Google AdSense sont activés, des tiers peuvent utiliser cookies, balises web, adresses IP et autres identifiants pour diffuser ou mesurer les annonces, selon les exigences de consentement applicables. Google explique cet usage sur policies.google.com/technologies/partner-sites. Gérez vos préférences et contactez-nous pour vos droits."
    ],
    [
      "الإعلانات وبيانات الأطراف الثالثة",
      "عند تفعيل خدمات إعلانية مثل Google AdSense قد تستخدم أطراف ثالثة ملفات تعريف الارتباط وإشارات الويب وعناوين IP ومعرفات أخرى لعرض الإعلانات وقياسها وفق متطلبات الموافقة. يشرح Google استخدام البيانات على policies.google.com/technologies/partner-sites. يمكنك إدارة تفضيلاتك والتواصل بشأن حقوقك."
    ]
  ],
  "terms": [
    [
      "Third-party downloads",
      "Software agreements are between you and the relevant publisher or store. Check the current license and avoid unauthorized copies. Do not use automated requests to disrupt the directory or impersonate the site."
    ],
    [
      "Téléchargements tiers",
      "Les contrats logiciels relèvent de l’éditeur ou de la boutique. Vérifiez la licence et évitez les copies non autorisées. N’utilisez pas de requêtes automatisées pour perturber le site ni usurper son identité."
    ],
    [
      "تنزيلات الأطراف الثالثة",
      "تخضع اتفاقيات البرامج للناشر أو المتجر. تحقق من الترخيص وتجنب النسخ غير المصرح بها. لا تستخدم الطلبات الآلية لتعطيل الموقع أو انتحال هويته."
    ]
  ],
  "cookie-policy": [
    [
      "Managing your choices",
      "Use Cookie preferences in the footer to change your selection. Browser settings can remove stored data. If advertising is enabled, additional consent controls may be required in certain regions; this policy does not certify compliance."
    ],
    [
      "Gestion des choix",
      "Utilisez les préférences de cookies du pied de page pour modifier votre choix. Le navigateur permet de supprimer les données stockées. Si la publicité est activée, des contrôles supplémentaires peuvent être requis selon la région."
    ],
    [
      "إدارة اختياراتك",
      "استخدم تفضيلات الكوكيز في التذييل لتعديل اختيارك. يمكنك حذف البيانات المخزنة من إعدادات المتصفح. قد تتطلب الإعلانات عند تفعيلها أدوات موافقة إضافية حسب المنطقة."
    ]
  ],
  "disclosure": [
    [
      "Recognizing partner offers",
      "An offer may involve a separate third-party website, its own eligibility rules and compensation to NEXDO. Do not confuse an offer with the software itself. You can decline the offer and use the official publisher destination. Never provide sensitive information unless you trust the provider."
    ],
    [
      "Identifier les offres partenaires",
      "Une offre peut mener vers un site tiers avec ses propres conditions et une rémunération pour NEXDO. Elle est distincte du logiciel. Vous pouvez la refuser et utiliser la destination officielle. Ne transmettez pas de données sensibles à un prestataire non fiable."
    ],
    [
      "تمييز عروض الشركاء",
      "قد يؤدي العرض إلى موقع طرف ثالث بشروط خاصة وتعويض لـ NEXDO. العرض منفصل عن البرنامج ويمكن رفضه واستخدام وجهة الناشر الرسمية. لا تقدم معلومات حساسة لمزود غير موثوق."
    ]
  ],
  "copyright": [
    [
      "How to submit a notice",
      "Email the exact page URL, identify the protected material and explain your authority and requested action. Include a reply address. Avoid sending unrelated personal documents; additional evidence may be requested if necessary."
    ],
    [
      "Envoyer un signalement",
      "Envoyez par courriel l’URL exacte, identifiez le contenu protégé, précisez votre qualité et l’action demandée. Ajoutez une adresse de réponse. Évitez les documents personnels sans rapport."
    ],
    [
      "إرسال إشعار",
      "أرسل الرابط الدقيق وحدد المادة المحمية وصفة مقدم الطلب والإجراء المطلوب وعنوانا للرد. تجنب المستندات الشخصية غير المرتبطة بالطلب."
    ]
  ],
  "disclaimer": [
    [
      "Making informed decisions",
      "Verify the publisher’s current instructions and system requirements. Scan downloaded files using reputable security tools and review permissions before installing. External content may change without notice."
    ],
    [
      "Décisions éclairées",
      "Vérifiez les instructions et exigences actuelles de l’éditeur. Analysez les fichiers avec des outils de sécurité fiables et examinez les autorisations avant installation. Les contenus externes peuvent évoluer."
    ],
    [
      "اتخاذ قرار واع",
      "تحقق من تعليمات الناشر ومتطلبات النظام الحالية. افحص الملفات بأدوات أمان موثوقة وراجع الأذونات قبل التثبيت. قد يتغير المحتوى الخارجي دون إشعار."
    ]
  ]
}
def policy_navigation(lang,slug):
    i=LOCALES.index(lang)
    label=('Related information','Informations utiles','معلومات ذات صلة')[i]
    links=''.join(f'<a href="{path(lang,k)}">{esc(PAGES[k][i][0])}</a>' for k in PAGES if k!=slug)
    return f'<nav class="nexdo-policy-links" aria-label="{label}"><h2>{label}</h2>{links}</nav>'
def prepare():
    for slug,items in PAGES.items():
        for i,lang in enumerate(LOCALES):
            title,desc,heading,body=items[i];prefix='' if lang=='en' else '/'+lang
            alternatives=''.join(f'<link rel="alternate" hreflang="{l}" href="{BASE+path(l,slug)}">' for l in LOCALES)+f'<link rel="alternate" hreflang="x-default" href="{BASE+path("en",slug)}">'
            langs=''.join(f'<a lang="{l}" href="{path(l,slug)}">{l.upper()}</a>' for l in LOCALES)
            links=f'<a href="{prefix}/contact.html">{esc(PAGES["contact"][i][0])}</a>' if slug!='contact' else f'<a href="{CONTACT}">contact@nexdo.tech</a>'
            extra_heading,extra_body=POLICY_EXTRA[slug][i]
            google_link='<p><a href="https://policies.google.com/technologies/partner-sites" rel="noopener noreferrer">Google — partner-site data</a></p>' if slug=='privacy-policy' else ''
            email_link=f'<p class="nexdo-policy-email"><a href="{CONTACT}">contact@nexdo.tech</a></p>'
            page=f'<!doctype html><html lang="{lang}" dir="{"rtl" if lang=="ar" else "ltr"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><title>{esc(title)} | NEXDO</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{BASE+path(lang,slug)}">{alternatives}<script src="/assets/legal-page-init.js"></script><link rel="stylesheet" href="/assets/site.css"><link rel="stylesheet" href="/assets/page-quality.css"><link rel="icon" href="/assets/favicon.svg"></head><body><header class="header"><nav class="wrap nav"><a class="brand" href="{prefix}/"><span class="brand-word"><span class="brand-hot">NEXDO</span><small>.TECH</small></span></a><div class="navlinks"></div><div class="lang-switch">{langs}</div></nav></header><main class="wrap legal nexdo-policy" id="main"><div class="nexdo-policy-intro"><h1>{esc(title)}</h1><p>{esc(desc)}</p></div><article class="nexdo-policy-content"><h2>{esc(heading)}</h2><p>{esc(body)}</p><section class="nexdo-policy-section"><h2>{esc(extra_heading)}</h2><p>{esc(extra_body)}</p>{google_link}</section><div class="nexdo-policy-actions">{email_link}<p>{links if slug!="contact" else ""}</p></div></article>{policy_navigation(lang,slug)}</main><footer class="footer"></footer><script defer src="/assets/mobile-nav.js"></script><script defer src="/assets/download-gate.js"></script></body></html>'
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
('Facebook','https://www.facebook.com/get.nexdo.tech','M14 8h3V4h-3c-3 0-5 2-5 5v3H6v4h3v8h4v-8h4l1-4h-5V9c0-1 .3-1 1-1z'),
('X','https://twitter.com/intent/tweet?url=https%3A%2F%2Fnexdo.tech%2F&text=NEXDO.TECH','M18.9 2H22l-6.8 7.8L23.2 22h-6.3l-4.9-7.4L5.5 22H2.3l7.3-8.4L1.8 2h6.5l4.4 6.8L18.9 2ZM17.8 20h1.7L7.4 4H5.5l12.3 16Z'),
('Reddit','https://www.reddit.com/u/BEONTooP/s/MdBTsjJun6','M24 12a12 12 0 0 1-24 0 12 12 0 0 1 24 0zm-4.1 0a1.8 1.8 0 0 0-3.1-1.2 9 9 0 0 0-4.4-1.4l.8-3.5 2.4.6a1.2 1.2 0 1 0 .2-.8l-3-.7a.5.5 0 0 0-.6.4l-.9 4a9 9 0 0 0-4.4 1.4 1.8 1.8 0 1 0-1.9 2.9l-.1.7c0 2.8 3.2 5.1 7.1 5.1s7.1-2.3 7.1-5.1l-.1-.7a1.8 1.8 0 0 0 .9-1.7zM8.3 14.4a1.3 1.3 0 1 1 0-2.6 1.3 1.3 0 0 1 0 2.6zm7.5 2.3c-1.1 1.1-3.1 1.2-3.8 1.2s-2.7-.1-3.8-1.2a.5.5 0 0 1 .7-.7c.7.7 2 .9 3.1.9s2.4-.2 3.1-.9a.5.5 0 1 1 .7.7zm-.1-2.3a1.3 1.3 0 1 1 0-2.6 1.3 1.3 0 0 1 0 2.6z'),
('Discord','https://discord.gg/2h7UcT7e7','M20.317 4.37a19.8 19.8 0 0 0-4.885-1.515.07.07 0 0 0-.076.035c-.21.375-.444.864-.608 1.25a18.3 18.3 0 0 0-5.488 0 12.6 12.6 0 0 0-.617-1.25.08.08 0 0 0-.076-.035A19.7 19.7 0 0 0 3.68 4.37a.07.07 0 0 0-.032.027C.533 9.05-.32 13.58.1 18.057c.002.022.014.043.031.057a19.9 19.9 0 0 0 5.993 3.03.08.08 0 0 0 .084-.027 14.2 14.2 0 0 0 1.225-1.993.07.07 0 0 0-.041-.104 13 13 0 0 1-1.872-.892.08.08 0 0 1-.008-.125c.126-.094.252-.192.372-.29a.08.08 0 0 1 .078-.01c3.928 1.793 8.18 1.793 12.061 0a.08.08 0 0 1 .079.009c.12.098.246.197.373.291a.08.08 0 0 1-.006.125c-.598.35-1.224.65-1.873.891a.08.08 0 0 0-.04.105c.36.699.77 1.365 1.224 1.993a.08.08 0 0 0 .084.028 19.8 19.8 0 0 0 6.002-3.03.08.08 0 0 0 .031-.056c.5-5.177-.838-9.67-3.548-13.66a.06.06 0 0 0-.032-.028zM8.02 15.33c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.211 0 2.176 1.096 2.157 2.42 0 1.333-.955 2.418-2.157 2.418zm7.974 0c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.211 0 2.176 1.096 2.157 2.42 0 1.333-.946 2.418-2.157 2.418z'),
('Telegram','https://t.me/share/url?url=https%3A%2F%2Fnexdo.tech%2F&text=NEXDO.TECH','M12 0a12 12 0 1 0 0 24 12 12 0 0 0 0-24zm5.89 8.16-1.97 9.28c-.15.66-.54.82-1.1.51l-3-2.21-1.45 1.4c-.16.16-.3.3-.61.3l.22-3.06 5.56-5.03c.24-.22-.05-.34-.38-.12l-6.87 4.33-2.96-.92c-.64-.2-.65-.64.14-.95l11.57-4.46c.54-.2 1.01.13.85.93z'))
def new_badge(soup,lang):
    badge=soup.new_tag('span',attrs={'class':'nexdo-new-badge','aria-hidden':'true'})
    badge.string={'en':'NEW','fr':'NOUV.','ar':'جديد'}[lang]
    return badge

def build_social_topbar(soup,header,lang):
    for old in soup.select('body > .nexdo-social-topbar'):old.decompose()
    bar=soup.new_tag('div',attrs={'class':'nexdo-social-topbar'})
    inner=soup.new_tag('div',attrs={'class':'wrap nexdo-social-topbar-inner','dir':'ltr'})
    ticker=soup.new_tag('button',attrs={'class':'nexdo-topbar-ticker','type':'button','aria-pressed':'false','aria-label':{'en':'Pause announcements','fr':'Mettre les annonces en pause','ar':'إيقاف حركة الإعلانات'}[lang],'dir':'rtl' if lang=='ar' else 'ltr'})
    for i,message in enumerate(TOPBAR_MESSAGES[lang]):
        span=soup.new_tag('span',attrs={'class':'nexdo-topbar-message','data-index':str(i)})
        copy=soup.new_tag('span',attrs={'class':'nexdo-topbar-copy'})
        copy.string=message
        span.extend((copy,new_badge(soup,lang)))
        ticker.append(span)
    group=soup.new_tag('div',attrs={'class':'nexdo-topbar-controls'})
    for name,url,path_data in TOPBAR_SOCIAL:
        label=({'en':'Open ','fr':'Ouvrir ','ar':'فتح '} if name in ('Facebook','Reddit','Discord') else {'en':'Share on ','fr':'Partager sur ','ar':'مشاركة على '})[lang]+name
        a=soup.new_tag('a',attrs={'class':'nexdo-social-icon','href':url,'target':'_blank','rel':'noopener noreferrer','aria-label':label,'title':label})
        svg=soup.new_tag('svg',attrs={'viewBox':'0 0 24 24','aria-hidden':'true','focusable':'false','xmlns':'http://www.w3.org/2000/svg'})
        svg.append(soup.new_tag('path',attrs={'d':path_data,'fill':'currentColor'}));a.append(svg);group.append(a)
    inner.append(ticker);inner.append(group);bar.append(inner);header.insert_before(bar)

BENEFIT_COPY={
 'en':('Platform benefits',('Fast access','Find the right tools quickly.'),('Official links','Sources from publishers and stores.'),('Easy to use','Made for mobile and desktop.')),
 'fr':('Nos engagements',('Accès rapide','Trouvez vos outils plus rapidement.'),('Liens officiels','Sources des éditeurs et boutiques.'),('Facile à utiliser','Sur mobile et ordinateur.')),
 'ar':('مزايا المنصة',('وصول سريع','تصفح الأدوات بسرعة وسهولة.'),('روابط رسمية','المصادر الرسمية للمطورين والمتاجر.'),('سهل الاستخدام','مصمم للهاتف والكمبيوتر.'))
}
BENEFIT_ICONS=(
 ('m13 2-9 11h7l-1 9 10-12h-7z',),
 ('M12 2 3 6v6c0 5.5 3.3 8.5 9 10 5.7-1.5 9-4.5 9-10V6z','m8 12 3 3 5-6'),
 ('m12 2 9 5-9 5-9-5zM3 12l9 5 9-5M3 17l9 5 9-5',)
)
def build_footer_benefits(soup,footer,lang):
    # Static shared footer component, identical on all public pages.
    for old in soup.select('.nexdo-footer-trust'):old.decompose()
    labels=BENEFIT_COPY[lang]
    strip=soup.new_tag('section',attrs={'class':'nexdo-trust-row nexdo-footer-trust nexdo-signal-strip','role':'group','aria-label':labels[0]})
    for i,((title,description),paths) in enumerate(zip(labels[1:],BENEFIT_ICONS)):
        item=soup.new_tag('div',attrs={'style':f'--trust-index:{i};--signal-index:{i}'})
        svg=soup.new_tag('svg',attrs={'viewBox':'0 0 24 24','aria-hidden':'true','focusable':'false','xmlns':'http://www.w3.org/2000/svg'})
        for d in paths:svg.append(soup.new_tag('path',attrs={'d':d}))
        copy=soup.new_tag('div',attrs={'class':'nexdo-signal-copy'})
        strong=soup.new_tag('strong');strong.string=title
        span=soup.new_tag('span');span.string=description
        copy.append(strong);copy.append(span);item.append(svg);item.append(copy);strip.append(item)
    footer.insert_before(strip)

def public_faq_templates():
    """Use the localized homepage FAQ as the single canonical source."""
    templates={}
    for i,lang in enumerate(LOCALES):
        home=SITE/('' if lang=='en' else lang)/'index.html'
        soup=BeautifulSoup(home.read_text(encoding='utf-8'),'html.parser')
        faq=soup.select_one('section.nexdo-prefooter-faq, main section.faq')
        if not faq:raise RuntimeError('Missing homepage FAQ: '+lang)
        faq['class']=['wrap','faq','nexdo-prefooter-faq']
        enhance_home_faq(soup,faq,i)
        if len(faq.select('.nexdo-faq-grid > details'))!=9:
            raise RuntimeError('Expected nine public FAQs: '+lang)
        templates[lang]=faq
    return templates

def build_public_faq(soup,footer,template):
    # Remove legacy catalog FAQ and any earlier copy, but keep app-specific guides.
    for old in soup.select('section.nexdo-prefooter-faq, section.wrap.faq'):
        if old.has_attr('data-nexdo-guide') or 'nexdo-guide-faq' in old.get('class',[]):continue
        old.decompose()
    footer.insert_before(deepcopy(template))

META_PIXEL_ID='1129371743022058'
META_PIXEL_JS="""!function(f,b,e,v,n,t,s)
{if(f.fbq)return;n=f.fbq=function(){n.callMethod?
n.callMethod.apply(n,arguments):n.queue.push(arguments)};
if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';
n.queue=[];t=b.createElement(e);t.async=!0;
t.src=v;s=b.getElementsByTagName(e)[0];
s.parentNode.insertBefore(t,s)}(window, document,'script',
'https://connect.facebook.net/en_US/fbevents.js');
fbq('init', '1129371743022058');
fbq('track', 'PageView');"""

def install_meta_pixel(soup):
    # Inert until explicit optional marketing consent; no unconditional noscript beacon.
    for old in soup.select('script[data-nexdo-meta-pixel]'):
        old.decompose()
    if not soup.head:return
    pixel=soup.new_tag('script',attrs={'type':'text/plain','data-nexdo-consent-tag':'1','data-nexdo-meta-pixel':META_PIXEL_ID})
    pixel.string=META_PIXEL_JS
    soup.head.append(pixel)

def policy_files():
    return [SITE/path(lang,slug).strip('/') for slug in PAGES for lang in LOCALES]

def finish(paths=None):
    import json
    from incremental_cache import StageCache, script_version, text_sha256
    from normalize_site import inject_gtm
    faq_templates=public_faq_templates()
    faq_sig=text_sha256(json.dumps({k:str(v) for k,v in faq_templates.items()},ensure_ascii=False,sort_keys=True))
    cache=StageCache('site_policies_finish',script_version(Path(__file__),faq_sig))
    targets=list(paths) if paths is not None else sorted(SITE.rglob('*.html'))
    valid_keys=set()
    for idx,p in enumerate(targets,1):
        rel=p.relative_to(SITE).as_posix()
        valid_keys.add(rel)
        raw=p.read_text(encoding='utf-8')
        digest=text_sha256(raw)
        hit,_=cache.match(rel,digest)
        if hit:continue
        soup=BeautifulSoup(inject_gtm(raw),'html.parser')
        lang=soup.html.get('lang','en') if soup.html else 'en';lang=lang if lang in LOCALES else 'en';i=LOCALES.index(lang);prefix='' if lang=='en' else '/'+lang
        for word in soup.select('header .brand-word'):
            hot=word.select_one('.brand-hot')
            if hot:
                for child in list(word.contents):
                    if isinstance(child,str) and child.strip().upper() in ('GET','GET.'):child.extract()
                hot.string='NEXDO'
        # Preserve the container references for audits but prevent automatic network requests.
        for script in soup.select('script[src*="googletagmanager.com/gtm.js"]'):
            script['type']='text/plain';script['data-nexdo-consent-tag']='1'
        install_meta_pixel(soup)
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
                a.append(BeautifulSoup('<span class="brand-word"><span class="brand-hot">NEXDO</span><small>.TECH</small></span>','html.parser').span)
            brand.append(a)
            build_public_faq(soup,footer,faq_templates[lang])
            build_footer_benefits(soup,footer,lang)
            d=soup.new_tag('p');d.string=PAGES['about'][i][1]
            d.append(new_badge(soup,lang));brand.append(d)
            groups=[
             (('Explore','Explorer','استكشف')[i],[(prefix+'/mobile/',('Mobile Apps','Applications mobiles','تطبيقات الهاتف')[i]),(prefix+'/games/',('Games','Jeux','الألعاب')[i]),(prefix+'/#library',('PC Software','Logiciels PC','برامج الكمبيوتر')[i]),(prefix+'/latest/',('Latest Apps','Nouveautés','أحدث التطبيقات')[i])]),
             (('Company & help','Entreprise et aide','الموقع والمساعدة')[i],[(path(lang,k),PAGES[k][i][0]) for k in ('about','help','contact','editorial-policy')]),
             (('Legal & transparency','Mentions et transparence','القانون والشفافية')[i],[(path(lang,k),PAGES[k][i][0]) for k in ('privacy-policy','terms','cookie-policy','disclosure','copyright','disclaimer')])]
            for group,(title,links) in enumerate(groups):
                nav=soup.new_tag('nav',attrs={'aria-label':title});outer.append(nav);h=soup.new_tag('h2');h.string=title;nav.append(h)
                for url,label in links:
                    a=soup.new_tag('a',href=url)
                    if group==0:
                        a['class']='nexdo-footer-explore-link'
                        copy=soup.new_tag('span');copy.string=label
                        a.extend((copy,new_badge(soup,lang)))
                    else:a.string=label
                    nav.append(a)
            bottom=soup.new_tag('div',attrs={'class':'wrap nexdo-footer-bottom'});footer.append(bottom)
            year=soup.new_tag('span',attrs={'data-nexdo-year':''});year.string='© 2026 NEXDO.TECH';bottom.append(year)
            pref=soup.new_tag('button',attrs={'type':'button','data-nexdo-cookie-preferences':''});pref.string=('Cookie preferences','Préférences de cookies','تفضيلات الكوكيز')[i];bottom.append(pref)
        for a in soup.select('a[href][target]'):
            u=urlparse(urljoin(BASE+'/',a['href']))
            if u.scheme in ('http','https') and u.hostname in ('nexdo.tech','get.nexdo.tech'):
                a.attrs.pop('target',None)
        new=str(soup)
        if new!=raw:
            p.write_text(new,encoding='utf-8')
            cache.update(rel,text_sha256(new))
        else:
            cache.update(rel,digest)
        if idx % 500 == 0 or idx == len(targets):
            print(f'SITE POLICIES FINISH: {idx}/{len(targets)}',flush=True)
    if paths is None:cache.prune(valid_keys)
    cache.save()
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
