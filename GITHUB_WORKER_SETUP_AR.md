# GET.NEXDO V8 — Cloudflare Workers adapter / دليل GitHub

هاد التعديل من نسخة V7 ديال Auto Agent: الموقع الحالي مربوط بـ **Cloudflare Worker** اسمو `nexdo` والدومين `get.nexdo.tech`، ماشي Cloudflare Pages. لذلك بدّلنا أمر Pages بـ `wrangler deploy` اللي كينشر Static Assets ديال `site/` على Worker.

## مهم قبل النشر

**النشر على Worker اسمه `nexdo` كيبدل كود ومحتوى Worker الموجود.** إلا كان Worker فيه API endpoints أو Bindings أو منطق آخر، الملف البسيط `wrangler.jsonc` ما كيحافظش تلقائياً على هاد الكود. خذ Backup وراجع إعدادات Worker الحالي أولاً. بغرض السلامة، النشر الإنتاجي أوتوماتيكياً **موقوف افتراضياً**. GitHub Agent يقدر يبني ويحدث ملفات `site/` فالـRepository، ولكن ما كينشرهاش للموقع حتى تأكد Preview وتفعّل Variable.

### 1. رفع الملفات للـRepository اللي عندك

عوض أو حدّث هاد الملفات فالجذر (root):

- `.github/workflows/auto-publish.yml` — نسخة معدلة باش تنشر على Workers.
- `.github/workflows/worker-preview.yml` — أول اختبار آمن كيحمّل Worker Version بلا ما يفعلها فـProduction.
- `wrangler.jsonc` — الإعدادات الموجهة لـWorker `nexdo`، المجلد `./site`.

باقي V7 كما هو: `auto_agent/agent.py`, `site/`, إلخ. ما ترفعش ZIP وسط ZIP فـGitHub؛ خاص الملفات تكون مباشرة داخل root.

### 2. GitHub Secrets

Repository → Settings → Secrets and variables → Actions → Secrets:

- `CLOUDFLARE_API_TOKEN` — توكن عندو **Workers → Editor** للصلاحية المناسبة لنفس Worker (ماشي Pages Edit فقط).
- `CLOUDFLARE_ACCOUNT_ID` — Account ID ديال Cloudflare.
- `GEMINI_API_KEY` — مفتاح Gemini من Google AI Studio.

Variables:

- `GEMINI_MODEL` — اختياري حسب الموديلات المجانية المفعلة فحسابك.
- `ENABLE_WORKER_DEPLOY` — **خليه `false`** حتى تكمل Preview وQA؛ بعد الموافقة ديالك بدلو إلى `true`.

`PAGES_PROJECT` ما بقيناش كنحتاجوه فهاد الـWorkflow.

### 3. اختبار أولي بلا تعديل الموقع الحي

GitHub → Actions → **GET.NEXDO — Worker preview (no production deploy)** → Run workflow.

كيستخدم `wrangler versions upload`، وكيحاول يوفر Version URL للمعاينة إذا كانت Preview URLs متاحة. نشر نسخة PREVIEW ما كيبدلش الـProduction. راجع Chrome وMobile، الـ50+100 تطبيق، روابط الصور، `/latest/`، الـLocker، والصفحات EN/FR/AR.

إلا ما ظهرتش Version URL، راجع Preview URL setting فـCloudflare Worker. ملاحظة: رفع نسخة Staging كيعتمد على صلاحية Workers Editor.

### 4. تأكد من سلامة الإعدادات

- Worker اسمه `nexdo`، موجود ومربوط بـ `get.nexdo.tech`.
- `wrangler.jsonc` ما فيهش `routes` أو `route`: Cloudflare dashboard كيبقى يدير Custom Domain. `workers_dev: false` غادي يوقف رابط workers.dev العمومي عند النشر (ماشي Custom Domain).
- الملف الحالي مهيأ **لموقع Static Assets فقط**. إلا Worker الحالي فيه منطق ديناميكي، خاصنا نستورد الكود ديالو والـBindings وندمجهم قبل الإنتاج.
- خص Cloudflare Worker Token صلاحية نشر Workers؛ Pages Edit ما كتخدمش.

### 5. إطلاق النشر التلقائي فقط من بعد Preview

GitHub → Settings → Secrets and variables → Actions → Variables → `ENABLE_WORKER_DEPLOY` = `true`.

من بعد `Actions → GET.NEXDO — Discover and auto-publish PC apps (Worker)`, شغّل `discover` ثم `publish`، وراقب Actions وCloudflare Deployments و`https://get.nexdo.tech/latest/`.

الجدولة اليومية كتدير الاكتشاف وكيحاول تنشر حتى 10 تطبيقات جديدة بناء على أدلة حقيقية. ممكن ينشر أقل، وممكن يتأخر الـGitHub Schedule أو تصفى حصة Gemini Free. التشغيل اليومي **ما بداش تلقائياً بمجرد تحميل الملفات**؛ خاص GitHub Actions وSecrets يكونو فحسابك والإذن بالنشر يكون مفعلاً.

مصادر: https://developers.cloudflare.com/workers/static-assets/ ، https://developers.cloudflare.com/workers/wrangler/configuration/ ، https://developers.cloudflare.com/workers/authorization/workers/
