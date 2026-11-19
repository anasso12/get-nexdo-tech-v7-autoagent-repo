# كيفاش تربط Gemini Agent بالنشر التلقائي على GET.NEXDO.TECH

## شنو خدام وشنو مازال؟

الكود ديال الوكيل وملفات التشغيل وجدناهم واختبرنا إنشاء الصفحات ببيانات تجريبية. **مازال ما كاينش ربط حي:** Gemini API Key وCloudflare Token خاصهم يدخلوا في GitHub Secrets من طرف مالك الحساب. ما نحتاجوش ترسل ليا المفاتيح نهائياً.

## الخطوات الأساسية (مرة وحدة)

1. دخل لـ https://aistudio.google.com/apikey وولد مفتاح **Gemini API**، وشوف واش الموديل `gemini-2.5-flash-lite` متاح بالـ Free Tier فحسابك. الحدود كتبدل. مفتاح API يكون سرّي وما يتحطّش فـHTML ولا JavaScript ولا GitHub files.
2. أنشئ **Repository Private** فـ GitHub. فك ضغط `get-nexdo-tech-v7-autoagent-repo.zip` وارفع **المحتويات** كاملة (من ضمنها مجلد `.github` المخفي) لجذر الـrepo.
3. من GitHub > Settings > Secrets and variables > Actions زيد **Repository secrets**:
   - `GEMINI_API_KEY` = مفتاح Gemini.
   - `CLOUDFLARE_ACCOUNT_ID` = Account ID من Cloudflare.
   - `CLOUDFLARE_API_TOKEN` = توكن Cloudflare بصلاحية النشر فقط لمشروع Pages.
4. من نفس الصفحة > **Variables** زيد `PAGES_PROJECT` = الاسم الحقيقي للمشروع اللي مربوط بـ `get.nexdo.tech` داخل Cloudflare Pages، و `GEMINI_MODEL` إذا بغيتي موديل آخر من الـFree Tier.
5. تأكد workflow GitHub Actions مفعّل وعندو `contents:write`. سكريبت البرنامج كيعمل Commit ويرفع آخر نسخة من الموقع، وWrangler كينشرها فـCloudflare Pages. **ما تحتاجش تبدل مشروع Cloudflare الحالي إلى Git Integration**.
6. ارفع مرة وحدة ZIP ديال `site` لمشروع Cloudflare Pages إذا V7 مازال ما منشور.
7. من GitHub > Actions > `GET.NEXDO — Discover and auto-publish PC apps` شغل `discover` يدوياً، وراقب عدد التطبيقات اللي لقاها. بعدها شغل `publish` باش تنشر أول تطبيق. تحقّق أن الرابط `https://get.nexdo.tech/latest/` فيه أول تطبيق.

## الجدولة

بحث يومي 06:17 UTC، وبعدو نشر تطبيق واحد فكل فترة: 08:11، 09:41، 11:11، 12:41، 14:11، 15:41، 17:11، 18:41، 20:11، 22:11 UTC. المغرب غالباً +1 فبعض فترات السنة، وقد يتبدل التوقيت بسبب رمضان/الساعة القانونية؛ أوقات GitHub مضبوطة UTC.

## شنو كيدير AI قبل النشر؟

- كيجمع إشارات Google Trends RSS ومشاريع GitHub اللي عندها إصدارات مثبت Desktop، توثيق README، رخصة معروفة، ونشاط حديث.
- Gemini كيختار حدا 10 تطبيقات من المرشحين ذوي أدلة حقيقية. ماشي ضروري يلقى 10 تطبيقات كل نهار: إلا ما لقاهمش كينشر أقل أو صفر.
- كل تطبيق جديد كينشئ ليه 3 صفحات (EN/FR/AR) مع Title/Description/Canonical/Hreflang/Schema/Alt Text وروابط الناشر الرسمية. كيزيد روابط الكروت فالصفحة الرئيسية والتصنيف وLatest، ويحدّث Sitemap.
- **ما كاينش رقم بحث يومي مؤكد** إلا بتوفير بيانات موثوقة من مصدر قياس فعلي. Github Stars والنشاط ماشي هو Search Volume؛ ما نقولوش "viral" بلا دليل.
- ما كيتولّدش ملف تثبيت ولا كيتخزن فالموقع: المستخدم كيمشي لمصدر الناشر. Content Locker الحالي اختياري ولا عمره شرط للتنزيل.

## تكاليف وحدود

- Gemini API Free Tier: متوفر لبعض الموديلات والحصص كتبدل. 11 طلب AI فاليوم مخطط ليها، ولكن ممكن Free Tier يكون أقل، وبالتالي شي أيام ماينشرش 10.
- GitHub Actions: استهلاك حسب خطة الريبو، والـ schedule ممكن يتأخر أو يتفوت.
- Cloudflare Pages Free: كاين حد للبناء/النشر الشهري (تقريباً 500 حسب التوثيق الحالي). 10 نشرات يومياً تقريباً 300 فالشهر.
- Google: 10 × 3 صفحات كل نهار ممكن يتحسب محتوى منخفض القيمة إذا كان آلي بلا فائدة إضافية. لذلك خاص تقييم دوري للنصوص، صور حقيقية مرخصة، وروابط سليمة.

## أين أجد الجديد؟

- https://get.nexdo.tech/latest/
- https://get.nexdo.tech/fr/latest/
- https://get.nexdo.tech/ar/latest/

هاد الروابط موجودة فالنسخة V7. إلا مازال ما تنشر حتى تطبيق جديد كيبانو فارغين عادي.

## إصلاح المشاكل

- `GEMINI_API_KEY missing` = زيد الـ secret الصحيح.
- `Gemini HTTP 429` = تجاوزتي الحصة؛ استعمل موديل مدعوم أو نقص عدد المقالات/زود الحصة بإرادتك.
- `No qualifying desktop apps` = ما لقاش مرشحين كافيين؛ ما كيخترعش تطبيقات.
- `Cloudflare deployment skipped` = ناقص `CLOUDFLARE_ACCOUNT_ID` أو `CLOUDFLARE_API_TOKEN`.
- `project not found` = راجع `PAGES_PROJECT` والربط فCloudflare.
- GitHub schedule تأخر = عادي؛ workflow قابل للتشغيل من Actions يدوياً.

راجع التفاصيل التقنية بالإنجليزية في `README.md`.
