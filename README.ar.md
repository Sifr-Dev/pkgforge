<p align="center"><img src="assets/brand/product.svg" alt="pkgforge" width="64" height="64"></p>

# pkgforge

[English](README.md) | العربية

أردت أن أحزّم أدواتي لأكثر من توزيعة لينكس من غير أن أتعلم عشر صيغ تحزيم من الصفر في كل مرة. يقرأ pkgforge ملف JSON صغيرًا واحدًا ويكتب وصفة التحزيم الأصلية لعشر وجهات: ديبيان، أوبونتو، آرتش، فيدورا، أوبن سوزي، ألباين، جنتو، نكس، فويد، وهوم برو. وفيه أيضًا قارئ وبانٍ ومدقق لملفات `.deb` كتبتها من وصف الصيغة دون الاعتماد على dpkg.

المشروع بلغة بايثون 3.10 فقط، بالمكتبة القياسية دون أي اعتماديات.

## ما الذي فُحص وما الذي لم يُفحص

شغّلت أدوات كل توزيعة نفسها على المخرجات. الجدول الكامل مع أسماء الأدوات وإصداراتها في [docs/verification.md](docs/verification.md). الخلاصة:

| الوجهة | الأداة الفعلية | المستوى |
|---|---|---|
| ديبيان، أوبونتو | dpkg-buildpackage 1.22.6 و lintian 2.117.0 | بُنيت وفُحصت |
| آرتش | makepkg 7.1.0 و namcap 3.6.0 | بُنيت، وملف .SRCINFO يطابق makepkg، وتحذير واحد من namcap |
| فيدورا، أوبن سوزي | RPM 6.1.0 و rpmlint 2.10.0 | بُنيت وفُحصت مع مرشحات موثقة |
| ألباين | abuild و apk-tools 3.0.11 و apkbuild-lint | بُنيت ووُقّعت وتحقق منها apk |
| نكس | Nix 2.36.0 | فحص `nix-instantiate --parse` فقط؛ `nix-build` محجوب بسياسة العزل | فحص صياغة |
| فويد | xlint من xtools | فحص ثابت فقط |
| جنتو | pkgcheck 0.10.34 | فحص ثابت فقط |
| هوم برو | ruby -c | فحص الصياغة فقط |

لم أتحقق من هوم برو إلا من الصياغة. جنتو وفويد فُحصتا ولم تُبنيا. فيدورا وأوبن سوزي بُنيتا بإصدار RPM من conda وليس داخل بيئة التوزيعة نفسها. نكس فُحصت صياغته فقط، و`nix-build` محجوب بسياسة العزل. التفاصيل وكل مرشح في ملف التحقق. وبوابة `verify/check_results.py` تفشل إذا كان `verify/results.json` مفقودًا أو قديمًا مقابل مصدر المثال أو بعدد غير متوقع من الوجهات أو الفحوص.

## التثبيت

```
pip install .
```

## الاستخدام

```
pkgforge init                       # يكتب pkgforge.json أوليًا من ملفات المشروع
pkgforge check                      # يتحقق من الملف
pkgforge generate --source-dir .    # أرشيف المصدر والمجاميع ووصفات الوجهات العشر
pkgforge generate -t arch nix -o out
pkgforge source -o dist             # أرشيف المصدر القابل لإعادة الإنتاج فقط
pkgforge deb inspect hello.deb      # أدوات deb: build و inspect و lint و verify و vercmp
```

أنظمة البناء المدعومة: make و cmake و python و rust و go و node و script. تُكتب الاعتماديات بأسماء منطقية مثل `openssl` أو `zlib` ويحوّلها pkgforge إلى اسم الحزمة في كل توزيعة. الاسم غير المعروف يمر كما هو ويُبلَّغ عنه، ويمكن تجاوزه لكل وجهة عبر `overrides`.

## أمور يسهل الخطأ فيها ويعالجها

- إصدارات ما قبل الإصدار النهائي. يصبح 1.2.0-rc1 هو 1.2.0~rc1 في ديبيان، و1.2.0 مع الإصدار 0.1.rc1 في RPM، و1.2.0_rc1 في جنتو وألباين وفويد، فيأتي الإصدار النهائي دائمًا بعد المرشح. انظر [docs/versions.md](docs/versions.md).
- أرشيفات مصدر قابلة لإعادة الإنتاج. الشجرة نفسها تعطي البايتات نفسها فتبقى المجاميع ثابتة في كل وصفة.
- تحويل رخص SPDX إلى أسماء جنتو وديبيان ونكس.
- ملاحظات صادقة. إذا كان المجموع مؤقتًا أو اسم اعتمادية غير معروف يقول التوليد ذلك.

## الاختبارات

```
cd tests && PYTHONPATH=../src python3 -m unittest discover
```

71 اختبارًا، وتشمل ملفات مرجعية لستة مشاريع أمثلة عبر الوجهات العشر، ومقارنة عشوائية لترتيب إصدارات ديبيان مع `dpkg --compare-versions` عند وجود dpkg، واختبارات بوابة التحقق في `tests/test_verify_gate.py`. لتحديث الملفات المرجعية بعد تغيير مقصود شغّل الاختبارات مع `PKGFORGE_UPDATE_GOLDEN=1`.

## التكامل المستمر

ملف `.github/workflows/ci.yml` فيه خمس وظائف: الاختبارات على بايثون 3.10 و3.12، وبناء ديبيان بـ `dpkg-buildpackage` و`lintian`، وبناء آرتش بـ `makepkg` مع إبقاء تحذير namcap ظاهرًا، ووظيفة تحقق تشغّل `verify/run_verification.py` على المضيف لوجهات أوبونتو وديبيان وهوم برو وترفع `verify/results-ci.json`، وبوابة تحديث تشغّل `verify/check_results.py`. كل وظيفة تذكر الوجهات التي لا تستطيع تشغيلها بدل اعتبارها ناجحة.

الجدول أدناه يوثّق إعادة إنتاج محلية لوظائف البناء في 2025-04-16 داخل أنظمة جذر نظيفة للتوزيعات تحت bubblewrap؛ والملف نفسه هو مصدر الحقيقة لحالة CI. النتائج: الاختبارات على أوبونتو 24.04 وبايثون 3.12.3 (67 اختبارًا حينها، والمجموعة الآن 71)، ووظيفة ديبيان (بُني الحزمة، و`lintian --pedantic` لم يُخرج أي ملاحظة)، ووظيفة آرتش (طابق `.SRCINFO` ناتج `makepkg --printsrcinfo`، وبُنيت الحزمة). الأوامر والمخرجات في [docs/ci-local.md](docs/ci-local.md). لم أُعِد نصف المصفوفة الخاص ببايثون 3.10 داخل حاوية.

## الرخصة

MIT. Mohamed Abdullah Salahi.

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="assets/brand/lockup-horizontal-light.svg"><img src="assets/brand/lockup-horizontal-dark.svg" alt="Sifr" width="240"></picture><br><sub>Part of <a href="https://salahi.dev">Sifr / صفر</a> · <a href="assets/brand/README.md">Brand assets</a></sub></p>
