# Using the skills

[العربية في الأسفل](#الاستخدام)

## Recommended: Skills CLI

Install from the consuming project directory so the selected agent can discover project-scoped skills. Inspect available names first:

```bash
npx skills add https://github.com/amralhorimy/fastapi-pro-skills --list
```

Select one skill and an agent explicitly:

```bash
npx skills add https://github.com/amralhorimy/fastapi-pro-skills \
  --agent codex --skill fastapi-pro-workflow
```

Add repeated `--skill <name>` options for additional skills. If you omit `--skill`, the CLI offers an interactive selection. The default is project scope; pass `-g` / `--global` only when you want skills available across projects. Avoid `--all` unless you intend to install all 13 skills. The CLI requires Node.js 22.20 or later. The [compatibility matrix](AGENT-COMPATIBILITY.md) separates native agent support, documented install paths, and paths exercised in temporary test projects.

## GitHub Copilot

GitHub's `gh skill` is an alternative official installer in public preview (GitHub CLI 2.90.0+). Preview the selected skill before installing it; GitHub warns that skills are unverified content:

```bash
gh skill preview amralhorimy/fastapi-pro-skills fastapi-pro-workflow
gh skill install amralhorimy/fastapi-pro-skills fastapi-pro-workflow \
  --agent github-copilot --scope project
```

The tested project target is `.agents/skills/`. For a personal installation, use `--scope user`; consult the current `gh skill install --help` because preview commands and supported Copilot surfaces may change. The repo's `scripts/install.sh` is not a Copilot installer.

## Claude Code-only fallback

The repository also provides a local-copy script for Claude Code. Run it from a clone of this repository:

```bash
./scripts/install.sh              # user-level: ~/.claude/skills
./scripts/install.sh --project    # project-level: ./.claude/skills
```

By default, it does not overwrite an existing skill directory. To intentionally replace skills, add `--force`:

```bash
./scripts/install.sh --force
./scripts/install.sh --project --force
```

Before replacing a skill, `--force` moves the current destination to a sibling backup named `<skill>.backup.<timestamp>.<pid>` (with a numeric suffix if needed), then installs the new copy. Check or remove backups yourself. Unknown or repeated options are rejected. This script only targets Claude Code paths; use Skills CLI or `gh skill` for the other agents.

## Agent locations at a glance

The agent's supported skill paths can vary by product surface. These are the paths used or documented for project installs:

- Claude Code: `.claude/skills/<skill-name>/SKILL.md`
- Codex: `.agents/skills/<skill-name>/SKILL.md`
- Cursor: `.agents/skills/<skill-name>/SKILL.md` (Cursor also documents `.cursor/skills/`)
- GitHub Copilot: `.agents/skills/<skill-name>/SKILL.md` through the tested `gh skill` project install; supported paths vary by Copilot surface

Do not infer runtime behavior from a file's presence. See [agent compatibility](AGENT-COMPATIBILITY.md) for what was actually tested.

## Claude.ai or API

For Claude.ai or APIs that accept packaged skill files, run:

```bash
./scripts/package_skills.sh
```

This creates `dist/<skill>.skill` archives. Upload them in Settings → Capabilities → Skills if available for your plan, or attach a skill's `SKILL.md` as project knowledge / paste it as instructions. Availability and interfaces depend on the product and plan.

## First prompts to try

- “Plan a FastAPI backend for <idea> in phases.” → `fastapi-phase-planning`
- “Create the project foundation.” → `fastapi-foundation`
- “Add a comments module (guided: I will write the code).” → `fastapi-add-module`
- “Audit this repo and give me a migration map.” → `fastapi-code-upgrade`
- “Design a personalised feed that runs on CPU.” → `fastapi-major-feature`

Put your project's conventions (package name, module list, secrets policy, default mode) into `AGENTS.md` or the agent's project instructions. Add an ADR whenever you reject a meaningful alternative. Keep the skills in a fork and adjust them as your architecture evolves.

---

## الاستخدام

[English](#using-the-skills)

## الموصى به: Skills CLI

شغّل الأمر من مجلد المشروع الذي تريد إتاحة المهارات فيه. اعرض أسماء المهارات أولاً:

```bash
npx skills add https://github.com/amralhorimy/fastapi-pro-skills --list
```

ثم اختر مهارة ووكيلًا صراحةً:

```bash
npx skills add https://github.com/amralhorimy/fastapi-pro-skills \
  --agent codex --skill fastapi-pro-workflow
```

أضف خيارات `--skill <name>` متكررة لاختيار مهارات أخرى. عند حذف `--skill`، يعرض CLI اختياراً تفاعلياً. النطاق الافتراضي هو المشروع الحالي؛ استخدم `-g` أو `--global` فقط إذا أردت إتاحة المهارات عبر مشاريع متعددة. تجنب `--all` إلا إذا كنت تقصد تثبيت المهارات الثلاث عشرة كلها. يتطلب CLI إصدار Node.js 22.20 أو أحدث. تشرح [مصفوفة التوافق](AGENT-COMPATIBILITY.md) دعم كل وكيل ومسارات التثبيت الموثقة والمسارات التي اختُبرت فعلياً في مشاريع مؤقتة.

## GitHub Copilot

يُعد `gh skill` مثبّتاً بديلاً رسمياً من GitHub، وهو في معاينة عامة ويتطلب GitHub CLI 2.90.0 أو أحدث. اعرض المهارة التي اخترتها قبل تثبيتها؛ إذ تحذّر GitHub من أن المهارات محتوى غير موثّق:

```bash
gh skill preview amralhorimy/fastapi-pro-skills fastapi-pro-workflow
gh skill install amralhorimy/fastapi-pro-skills fastapi-pro-workflow \
  --agent github-copilot --scope project
```

المسار الذي اختُبر للمشروع هو `.agents/skills/`. للتثبيت الشخصي استخدم `--scope user`. راجع `gh skill install --help` الحالي لأن واجهة المعاينة وواجهات Copilot المدعومة قد تتغير. ملف `scripts/install.sh` ليس مثبّتاً لـCopilot.

## بديل خاص بـClaude Code

يوفر المستودع أيضاً سكربتاً محلياً للنسخ إلى مسارات Claude Code. شغّله من نسخة محلية للمستودع:

```bash
./scripts/install.sh              # مستوى المستخدم: ~/.claude/skills
./scripts/install.sh --project    # مستوى المشروع: ./.claude/skills
```

افتراضياً، لا يستبدل مجلد مهارة موجوداً. لاستبدال المهارات صراحةً أضف `--force`:

```bash
./scripts/install.sh --force
./scripts/install.sh --project --force
```

قبل الاستبدال ينقل `--force` النسخة الحالية إلى نسخة احتياطية مجاورة باسم `<skill>.backup.<timestamp>.<pid>`، وقد يضيف لاحقة رقمية. راجع النسخ الاحتياطية أو احذفها بنفسك. تُرفض الوسائط غير المعروفة أو المكررة. يستهدف هذا السكربت مسارات Claude Code فقط؛ استخدم Skills CLI أو `gh skill` لبقية الوكلاء.

## مسارات الوكلاء باختصار

قد تختلف المسارات التي يدعمها الوكيل حسب واجهته. هذه المسارات موثقة أو اختُبرت لتثبيت المشروع:

- Claude Code: `.claude/skills/<skill-name>/SKILL.md`
- Codex: `.agents/skills/<skill-name>/SKILL.md`
- Cursor: `.agents/skills/<skill-name>/SKILL.md` (وتوثّق Cursor أيضاً `.cursor/skills/`)
- GitHub Copilot: `.agents/skills/<skill-name>/SKILL.md` عبر تثبيت `gh skill` المختبَر؛ وقد تختلف المسارات حسب واجهة Copilot

وجود الملف في المسار لا يثبت سلوك الوكيل أثناء التشغيل. راجع [مصفوفة توافق الوكلاء](AGENT-COMPATIBILITY.md) للاختبارات الفعلية.

## Claude.ai أو API

لـClaude.ai أو واجهات API التي تقبل ملفات مهارات مضغوطة، شغّل:

```bash
./scripts/package_skills.sh
```

ينشئ الأمر ملفات `dist/<skill>.skill`. ارفعها من Settings → Capabilities → Skills إن كانت متاحة في خطتك، أو أرفق ملف `SKILL.md` كمعرفة للمشروع أو الصقه كتعليمات. يعتمد توفر الميزة والواجهة على المنتج والخطة.

## طلبات أولية للتجربة

- «خطّط باكيند FastAPI لفكرة <X> على مراحل» ← `fastapi-phase-planning`
- «أنشئ أساس المشروع» ← `fastapi-foundation`
- «أضف وحدة تعليقات (وضع guided: سأكتب أنا الكود)» ← `fastapi-add-module`
- «دقّق هذا المستودع وأعطني خريطة ترحيل» ← `fastapi-code-upgrade`
- «صمّم feed مخصصاً يعمل بتكلفة CPU منخفضة» ← `fastapi-major-feature`

ضع اتفاقيات المشروع (اسم الحزمة، الوحدات، سياسة الأسرار، وضع العمل الافتراضي) في `AGENTS.md` أو تعليمات المشروع لدى الوكيل. أضف ADR عند رفض بديل هندسي مهم، واحتفظ بنسخة fork من المهارات وعدّلها مع تطور المعمارية.
