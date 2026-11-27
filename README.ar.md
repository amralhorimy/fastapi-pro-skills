# fastapi-pro-skills

العربية · [English](README.md)

**مهارات إرشادية ذات توجه معماري للوكلاء الأذكياء، تساعد على تصميم وبناء ومراجعة باكيند FastAPI كبير.**
تجمع طريقة عمل مستخلصة من كود إنتاجي حقيقي (monolith معياري بمعمارية hexagonal من 13 وحدة، workers على Redis Streams،
عدّادات قائمة على الأحداث، feed شخصي، سجل تدقيق بسلسلة HMAC، مراقبة Prometheus/Loki) ومن مشروعين أصغر للعرض:
تخطيط بمراحل، عقود أولاً، بناء من الداخل للخارج مع فرض المعمارية بالاختبارات، نظام أخطاء مركزي، workers وأحداث،
أمان وتدقيق، مراقبة، تحقق بالأدلة، وتوثيق صادق.
هذه إرشادات وأمثلة قابلة للتكييف، وليست قالباً جاهزاً يضمن الجاهزية للإنتاج أو الأمان. راجع كل توصية وفق مكدسك ونموذج
التهديد ومتطلبات التشغيل، ثم شغّل الفحوص المناسبة لمشروعك.

تعمل مع **Claude Code** و**مهارات Claude.ai** وأي وكيل يقرأ مجلدات `SKILL.md`
(انسخ المجلدات إلى مجلد المهارات عند الوكيل، أو الصق نص أي مهارة كتعليمات).

## المهارات

| المهارة | تستخدمها من أجل |
|---|---|
| `fastapi-pro-workflow` | نقطة البداية: اتفاق العمل، التوجيه إلى بقية المهارات، تعريف الإنجاز |
| `fastapi-phase-planning` | تقسيم هدف كبير إلى مراحل وخطوات مع شروط قبول |
| `fastapi-foundation` | بدء مشروع: الهيكل، الإعدادات، Docker، Nginx، الصحة، CI |
| `fastapi-contracts-types` | تعريف المخططات والأخطاء والأحداث وآلات الحالة قبل المنطق |
| `fastapi-add-module` | إضافة ميزة منفصلة كاملة (router/service/repository/اختبارات) |
| `fastapi-major-feature` | هندسة أنظمة الميزات الكبرى (ذكاء اصطناعي، feed، pipelines) ووثيقة تصميم |
| `fastapi-errors-logging` | نظام أخطاء بمسارين، سجلات منظّمة، معرّفات ربط، سجل تدقيق |
| `fastapi-security` | المصادقة، الصلاحيات، الرفع، تحديد المعدل، الأسرار، HTTPS، تقوية الخادم |
| `fastapi-observability` | الصحة، المقاييس، التتبع، التنبيهات، أدلة التشغيل |
| `fastapi-async-workers` | الطوابير، الـ workers، إعادة المحاولة، pub/sub، SSE، بث الرموز |
| `fastapi-testing-verification` | fakes، اختبارات API/تكامل، labs، اختبارات الفشل، التقييم، بوابات القبول |
| `fastapi-code-upgrade` | تدقيق الكود الموجود وإعادة هيكلته بأمان |
| `fastapi-docs-release` | README ثنائي اللغة، ADRs، CI، قائمة النشر |

## التثبيت


```bash
REPOSITORY_URL=https://github.com/amralhorimy/fastapi-pro-skills  # القيمة المعروضة ليست رابطاً حقيقياً
git clone "$REPOSITORY_URL" && cd fastapi-pro-skills
./scripts/install.sh              # ~/.claude/skills  (لكل المشاريع)
./scripts/install.sh --project    # ./.claude/skills  (نفّذه داخل مشروعك)
python3 scripts/validate_skills.py
```

افتراضياً، يحافظ التثبيت على مجلد كل مهارة موجود مسبقاً ويبلغ عن تخطيه. لاستبدال مهارات موجودة، أضف `--force`؛
ينشئ المثبّت أولاً نسخة احتياطية بجوار المهارة باسم `<skill>.backup.<timestamp>.<pid>` داخل مجلد الوجهة.
تُرفض الوسائط غير المعروفة أو المكررة. راجع [دليل الاستخدام](docs/USAGE.md) للتفاصيل.

يمكنك أيضاً نسخ `templates/CLAUDE.md` إلى جذر مشروعك ليلتزم الوكيل بالقواعد حتى لو لم تُفعَّل مهارة.

## الاستخدام

تحدّث مع الوكيل بشكل طبيعي، والمهارة تُفعَّل حسب نيّتك:

- «ابدأ باكيند FastAPI جديد لمشروع X» ← تخطيط + foundation
- «أضف التعليقات والإعجابات إلى الـ API» ← contracts + add-module
- «صمّم feed مخصّصاً وخفيف التكلفة» ← major-feature ثم مراحل
- «راجع مشروعي وحوّله لمستوى احترافي» ← code-upgrade
- «انقل استدعاء النموذج إلى worker منفصل مع بث» ← async-workers
- «جهّز المشروع للنشر على GitHub» ← docs-release

يدعم المستودع وضعين: **guided** (أنت تكتب الكود والوكيل يشرح ويراجع) و**delivery** (الوكيل يكتب الكود).
أخبره بما تفضّله مرة واحدة.

## نمطان للمعمارية

- **النمط A - monolith معياري hexagonal** (الافتراضي): `src/<pkg>/{modules,platform,shared,entrypoints}`، وكل وحدة
  `domain / application / adapters`، ويفرضها import-linter واختبارات AST.
- **النمط B - خفيف** (للمشاريع الصغيرة أو العروض): `src/app/modules/<m>/{routes,service,repo,...}` مع إضافة خدمات المنصة والعمّال الذين يحتاجهم المشروع فقط.

```
client -> Nginx -> API (adapters/http -> use case في application -> كيان/منافذ domain -> adapters/persistence -> platform)
use case -> حدث (Redis Stream) -> مجموعات استهلاك في حاويات workers (عدّادات، أرشيف، إشعارات ...)
use case -> مهمة (Redis Stream) -> worker -> نتيجة -> pub/sub -> SSE -> client
في كل خطوة: correlation id، سجلات منظّمة، مقاييس، أخطاء مُنمَّطة (مصنِّف واحد، مساران)
```
هذا رسم توضيحي فقط: الخدمات خيارات أمثلة لبعض مشاريع النمط A، وليست تبعيات لهذا المستودع أو متطلبات إلزامية لكل مشروع.

## المزيد

- [دليل الاستخدام](docs/USAGE.md)
- [المساهمة](CONTRIBUTING.md) · [سجل التغييرات](CHANGELOG.md) · [الأمان](SECURITY.md)

## المساهمة

المهارات ملفات Markdown عادية. اجعل كل `SKILL.md` أقل من 500 سطر، وضع المواد الطويلة في `references/`,
واجعل الوصف محدداً في *متى* تُفعَّل المهارة، ثم شغّل `python3 scripts/validate_skills.py`.

## الرخصة

MIT
