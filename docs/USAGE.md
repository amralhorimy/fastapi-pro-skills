# Using the skills

[العربية في الأسفل](#الاستخدام)

## Claude Code

The canonical repository URL is not set in this copy. Set `REPOSITORY_URL` to the real clone URL after confirming the GitHub owner and repository name. The sample value below is deliberately nonfunctional.

```bash
REPOSITORY_URL='<replace with the actual clone URL>'  # sample value is not a real URL
git clone "$REPOSITORY_URL" && cd fastapi-pro-skills
./scripts/install.sh              # user-level: ~/.claude/skills
./scripts/install.sh --project    # project-level: run inside your project -> ./.claude/skills
```

By default, the installer does not overwrite an existing skill directory: it leaves that directory untouched and reports it as preserved. To intentionally replace existing skills, add `--force`:

```bash
./scripts/install.sh --force
./scripts/install.sh --project --force
```

Before replacing a skill, `--force` moves the current destination to a sibling backup named `<skill>.backup.<timestamp>.<pid>` (with a numeric suffix if needed), then installs the new copy. Keep or remove the backup yourself after checking it. Unknown or repeated options are rejected; installation stops if it cannot stage or safely move the skill. You can combine `--project` and `--force` in either order.

Copy `templates/CLAUDE.md` to your project root as `CLAUDE.md` (or `AGENTS.md`) and fill in the last section. Restart the session.

## Claude.ai (web/desktop) or the API

```bash
./scripts/package_skills.sh       # creates dist/<skill>.skill (zip of each skill folder)
```

Upload the `.skill` files in Settings -> Capabilities -> Skills (availability depends on your plan), or attach a skill's
`SKILL.md` as project knowledge / paste it as instructions.

## Any other agent

Point the agent at the `skills/` folder, or paste `fastapi-pro-workflow/SKILL.md` first: it routes to the rest.

## First prompts to try

- "Plan a FastAPI backend for <idea> in phases." -> `fastapi-phase-planning`
- "Create the project foundation." -> `fastapi-foundation`
- "Add a comments module (guided: I will write the code)." -> `fastapi-add-module`
- "Audit this repo and give me a migration map." -> `fastapi-code-upgrade`
- "Design a personalised feed that runs on CPU." -> `fastapi-major-feature`

## Make it yours

Put your project's conventions (package name, module list, secrets policy, default mode) into `CLAUDE.md`. Add an ADR whenever you
reject a real alternative. Keep the skills in a fork and adjust as your architecture evolves.

---

## الاستخدام

عنوان المستودع الرسمي غير محدد في هذه النسخة. عيّن `REPOSITORY_URL` إلى عنوان النسخ الحقيقي بعد التأكد من مالك GitHub واسم المستودع؛ القيمة أدناه مؤقتة وغير صالحة كرابط.

**Claude Code:**

```bash
REPOSITORY_URL='<استبدله بعنوان النسخ الحقيقي>'  # القيمة المعروضة ليست رابطاً حقيقياً
git clone "$REPOSITORY_URL" && cd fastapi-pro-skills
./scripts/install.sh              # تثبيت للمستخدم: ~/.claude/skills
./scripts/install.sh --project    # تثبيت للمشروع: نفّذه داخله -> ./.claude/skills
```

افتراضياً، لا يستبدل المثبّت مجلد مهارة موجوداً: يتركه كما هو ويبلغ عن الحفاظ عليه. إذا أردت استبدال المهارات الموجودة صراحةً، أضف `--force`:

```bash
./scripts/install.sh --force
./scripts/install.sh --project --force
```

قبل استبدال أي مهارة، ينقل `--force` النسخة الحالية إلى نسخة احتياطية بجوارها باسم `<skill>.backup.<timestamp>.<pid>` (ويضيف لاحقة رقمية عند الحاجة)، ثم يثبت النسخة الجديدة. احتفظ بالنسخة الاحتياطية أو احذفها بنفسك بعد مراجعتها. تُرفض الوسائط غير المعروفة أو المكررة؛ ويتوقف التثبيت إذا تعذر تجهيز المهارة أو نقلها بأمان. يمكن الجمع بين `--project` و`--force` بأي ترتيب.

انسخ `templates/CLAUDE.md` إلى جذر مشروعك باسم `CLAUDE.md` (أو `AGENTS.md`) وأكمل القسم الأخير، ثم أعد تشغيل الجلسة.

**Claude.ai (ويب/سطح المكتب) أو API:** شغّل `./scripts/package_skills.sh` لإنشاء `dist/<skill>.skill` (ملف zip لكل مجلد مهارة)، ثم ارفع الملفات من Settings -> Capabilities -> Skills (بحسب الخطة)، أو أرفق `SKILL.md` كمعرفة للمشروع أو الصقه كتعليمات.

**أي وكيل آخر:** وجّهه إلى مجلد `skills/` أو الصق `fastapi-pro-workflow/SKILL.md` أولاً فهو يوجّه إلى البقية.

**جرّب أولاً:** «خطّط باكيند FastAPI لفكرة X على مراحل» ثم «أنشئ الأساس» ثم «أضف وحدة التعليقات (وضع guided)».
