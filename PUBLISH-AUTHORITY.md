# فصل سلطة النشر — حالة التنفيذ

## اللي خلص فعلاً (٩ ديسمبر ٢٠٢٦)
- حماية فرع `main` في جيت هاب مفعّلة: Require a pull request + Approvals = 1،
  Do not allow bypassing (بتطبق على الأدمن كمان)، Allow force pushes مقفولة، Allow deletions مقفولة.
- Auto-Deploy في Render متحول لـ Off.
- البوت مابقاش يقدر يكتب على `main` من الكود: `devmode.publish` و`devmode.rollback`
  بيرفعوا `DevError("publish-moved")`، و`move_branch` اتشال من العميل خالص.
  أي طلب تعديل من المالك بقى PR جاهز للمراجعة (`devmode.submit_pr`)، والرجوع PR كمان
  (`devmode.open_revert_pr`).

## اللي لسه محتاج إيد صاحب الحساب
1. Render → الخدمة → Environment: شيل `RENDER_DEPLOY_HOOK` من بيئة البوت (مابقاش محتاجه).
2. GitHub → Settings → Secrets and variables → Actions: ضيف `RENDER_DEPLOY_HOOK` بنفس اللينك.
3. GitHub → Settings → Environments: أنشئ بيئة اسمها `production` وفعّل Required reviewers وحط نفسك.
   الـworkflow `.github/workflows/deploy.yml` بيستنى موافقتك قبل أي نشر.
4. توكن البوت: يفضل يبقى `Contents: Read and write` على فرع بس + `Pull requests: Read and write`.
   ملاحظة صريحة: جيت هاب مابيفصلش صلاحية الكتابة على الفروع عن الكتابة على `main` في نفس التوكن؛
   الحماية الحقيقية هي قاعدة الفرع نفسها. متحاولش تشيل `Contents: Write` لأن البوت مش هيقدر يعمل commit على فرع.

## اللي بيفضل مفتوح (بصراحة)
- البوت لسه بيعمل commit على فروع — ده مقصود، الفروع مش خطرة.
- لو توكن البوت اتسرّب: اللي معاه التوكن يقدر يفتح PR، لكنه مش يقدر يدمج أو ينشر
  (الحماية على `main` بتطبق على الكل، والنشر محتاج موافقتك في بيئة `production`).
- لو حماية `main` اتشالت، الباتش لوحده مش كفاية.
