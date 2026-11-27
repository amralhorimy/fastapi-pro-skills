# fastapi-pro-skills

العربية · [English](README.md)

**سير عمل هندسي لبناء باكيند FastAPI موجّه للإنتاج بمساعدة الوكلاء الذكيين، وليس مجرد مجموعة prompts.**

توجّه المهارات الثلاث عشرة الوكيل عبر التخطيط والمعمارية والعقود والتنفيذ والاختبارات والأمان والمراقبة والاستعداد للإطلاق. وهي مستخلصة من monolith معياري hexagonal إنتاجي ومشاريع عرض أصغر. هذه إرشادات قابلة للتكييف، وليست قالباً جاهزاً أو ضماناً للجاهزية للإنتاج أو الأمان. راجع التوصيات وفق مكدسك ونموذج التهديد، ثم تحقّق منها في بيئتك.

## التثبيت

المثبّت الموحّد المقترح للوكلاء هو [Skills CLI من Vercel](https://github.com/vercel-labs/skills). شغّل الأوامر من المشروع الذي تريد إتاحة المهارات فيه:

```bash
npx skills add https://github.com/amralhorimy/fastapi-pro-skills --list
npx skills add https://github.com/amralhorimy/fastapi-pro-skills --agent claude-code --skill fastapi-pro-workflow
```

استبدل `claude-code` بـ `codex` أو `cursor` للوكيل المناسب. أضف `--skill <name>` لاختيار مهارات أخرى. من دون `--skill` يعرض CLI اختياراً تفاعلياً، ومن دون `-g` يكون التثبيت خاصاً بالمشروع. استخدم `-g` فقط إذا أردت التثبيت للمستخدم عبر المشاريع. يتطلب CLI إصدار Node.js 22.20 أو أحدث. راجع [مصفوفة التوافق والاختبارات](docs/AGENT-COMPATIBILITY.md) و[دليل الاستخدام](docs/USAGE.md)، بما في ذلك تعليمات GitHub Copilot.

الملف `scripts/install.sh` هو **بديل خاص بـClaude Code** ينسخ المهارات إلى `.claude/skills` أو `~/.claude/skills`، وليس مثبّتاً موحداً للوكلاء. يحافظ افتراضياً على مجلدات المهارات الموجودة؛ استخدم `--force` لاستبدالها بعد إنشاء نسخة احتياطية.

## المهارات

| المهارة | تستخدمها من أجل |
|---|---|
| `fastapi-pro-workflow` | نقطة البداية: اتفاق العمل، التوجيه إلى بقية المهارات، تعريف الإنجاز |
| `fastapi-phase-planning` | تقسيم هدف كبير إلى مراحل وخطوات مع شروط قبول |
| `fastapi-foundation` | بدء مشروع: الهيكل، الإعدادات، Docker، Nginx، الصحة، CI |
| `fastapi-contracts-types` | تعريف المخططات والأخطاء والأحداث وآلات الحالة قبل المنطق |
| `fastapi-add-module` | إضافة ميزة منفصلة كاملة (router/service/repository/اختبارات) |
| `fastapi-major-feature` | هندسة الميزات الكبرى (ذكاء اصطناعي، feed، pipelines) ووثيقة تصميم |
| `fastapi-errors-logging` | نظام أخطاء بمسارين، سجلات منظّمة، معرّفات ربط، سجل تدقيق |
| `fastapi-security` | المصادقة والصلاحيات والرفع وتحديد المعدل والأسرار وHTTPS وتقوية الخادم |
| `fastapi-observability` | الصحة والمقاييس والتتبع والتنبيهات وأدلة التشغيل |
| `fastapi-async-workers` | الطوابير والـ workers وإعادة المحاولة وpub/sub وSSE وبث الرموز |
| `fastapi-testing-verification` | fakes واختبارات API/تكامل واختبارات الفشل والتقييم وبوابات القبول |
| `fastapi-code-upgrade` | تدقيق الكود الموجود وإعادة هيكلته بأمان |
| `fastapi-docs-release` | README ثنائي اللغة وADRs وCI وقائمة الإطلاق |

## الاستخدام

تحدّث مع الوكيل بشكل طبيعي، والمهارات مهيأة للتفعيل وفق المهمة:

- «ابدأ باكيند FastAPI جديد لمشروع X» ← التخطيط + الأساس
- «أضف التعليقات والإعجابات إلى الـ API» ← العقود + إضافة وحدة
- «صمّم feed مخصّصاً وخفيف التكلفة» ← هندسة الميزات ثم التخطيط المرحلي
- «راجع مشروعي وحوّله لمستوى احترافي» ← تدقيق الكود وتحديثه
- «انقل استدعاء النموذج إلى worker منفصل مع بث» ← العمال غير المتزامنين
- «جهّز المشروع للنشر على GitHub» ← التوثيق والإطلاق

اختر وضع **guided** (تكتب أنت والوكيل يشرح ويراجع) أو **delivery** (الوكيل يكتب) بوضوح عندما يكون ذلك مهماً.

## المشروع المرجعي والقرارات الهندسية

يوضح [المشروع المرجعي القابل للتشغيل](examples/reference-project/README.md) app factory ووحدتي `notes` و`comments` وفحوص الملكية وidempotency واختبارات المعمارية ومساعدات عامل Redis Streams. مُرمّز التوكن فيه تعليمي بوضوح وليس نظام هوية للإنتاج. يتضمن المشروع اختبارات حتمية باستخدام fakes واختبار تكامل اختياري مع Redis حقيقي.

- [شرح Before / After لإعادة الهيكلة](docs/BEFORE-AFTER.md)
- [القرارات الهندسية والمفاضلات](docs/ENGINEERING-DECISIONS.md)
- [ستة سيناريوهات تقييم عملية](evals/SCENARIOS.md) و[نتائج التنفيذ المسجلة](evals/RESULTS.md)

## الأنماط المعمارية

- **النمط A — monolith معياري hexagonal** (الافتراضي): `src/<pkg>/{modules,platform,shared,entrypoints}`، وكل وحدة تفصل `domain / application / adapters`، وتفرض حدود الاستيراد عبر import-linter واختبارات AST.
- **النمط B — خفيف** (للمشاريع الصغيرة أو العروض): `src/app/modules/<m>/{routes,service,repo,...}` مع خدمات المنصة والعمال الذين يحتاجهم المشروع فقط.

```text
client -> Nginx -> API (HTTP adapter -> use case -> domain ports -> persistence adapter -> platform)
use case -> event (Redis Stream) -> consumer groups داخل حاويات workers
use case -> job (Redis Stream) -> worker -> result -> pub/sub -> SSE -> client
عبر جميع الخطوات: correlation id وسجلات منظمة ومقاييس وأخطاء مُنمَّطة
```

هذا رسم توضيحي وليس مكدساً إلزامياً. Redis وNginx وMongoDB والبنية التحتية الأخرى خيارات، وليست تبعيات لهذا المستودع.

## حالة التحقق

شُغّلت فحوص المهارات ومجموعة اختبارات المشروع المرجعي محلياً، وأُضيف تشغيلها إلى إعداد CI. اختُبرت مسارات التثبيت عبر Skills CLI لوكلاء Claude Code وCodex وCursor وGitHub Copilot، كما اختُبر `gh skill preview` والتثبيت لـCopilot. هذه الاختبارات تثبت **اكتشاف المهارات وتثبيتها في المسارات المستهدفة، ولا تثبت تشغيلها داخل تطبيقات الوكلاء نفسها**. راجع مصفوفة التوافق ونتائج التقييم لمعرفة النطاق والقيود بدقة.

## المساهمة

المهارات ملفات Markdown عادية. اجعل كل `SKILL.md` أقل من 500 سطر، وضع المواد الطويلة في `references/`، واجعل الوصف محدداً في وقت التفعيل، ثم شغّل `python3 scripts/validate_skills.py`.

## الرخصة

MIT. راجع [LICENSE](LICENSE).
