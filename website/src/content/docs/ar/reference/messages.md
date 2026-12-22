---
title: الرسائل والأخطاء
description: معنى كل رسالة وكيف تحلها. ابحث في هذه الصفحة عن الكلمات التي تراها.
tableOfContents:
  maxHeadingLevel: 2
---

استخدم <span dir="ltr"><kbd>Ctrl</kbd> <kbd>F</kbd></span> للعثور على الكلمات التي تراها على شاشتك. الرسائل بالإنجليزية كما في البرنامج.

## تسجيل الدخول والرمز

| الرسالة | ماذا تفعل |
|---|---|
| **Run Islam space orchestrator login first.** | لم تسجل الدخول. سجّل الدخول برمزك: `islam space orchestrator login`. |
| **This token is not valid.** | الرمز غير صالح. انسخ الرمز كاملًا مرة أخرى دون مسافات. وإن لم ينجح، فاطلب رمزًا جديدًا. |
| **This token is already used on another computer.** | يعمل الرمز على حاسوب واحد. اطلب ممن أعطاك إياه أن يفصل الحاسوب القديم. |
| **This account is waiting for the operator's approval.** | الحساب ينتظر الموافقة. انتظرها، ثم سجّل الدخول مرة أخرى. |
| **This token has expired.** | انتهت صلاحية الرمز. اطلب رمزًا جديدًا. |
| **This is an operator token.** | لصقت رمزًا مخصصًا لإدارة الحسابات. الصق رمز مستخدم. |
| **Sign in again on this computer.** | انتهت جلستك. سجّل الدخول بالرمز نفسه. |
| **Enable an OS credential store to use hosted access.** | ليس في النظام مخزن كلمات مرور، وهذا شائع في خوادم Linux. ثبّت واحدًا، مثل GNOME Keyring، أو استخدم الفحص المجاني. |
| **Wait for the current analysis to finish, then sign in.** | لا يمكنك تغيير الحساب أثناء التحليل. |

## التحليلات بالذكاء الاصطناعي

| الرسالة | ماذا تفعل |
|---|---|
| **Daily AI budget reached** | انتهت الميزانية اليومية. انتظر حتى منتصف الليل بتوقيت UTC، أو اطلب ميزانية أكبر. وتبقى الفحوصات المجانية تعمل. |
| **Daily run quota reached**، **Monthly run quota reached** | بلغت عدد التحليلات المسموح به لليوم أو للشهر. انتظر، أو اطلب حدًا أعلى. |
| **Hosted AI is paused by the operator** | الخدمة متوقفة للجميع. حاول لاحقًا. |
| **Another AI request from this account is still running** | ما زال طلب آخر يعمل. انتظر نحو دقيقتين وحاول مرة أخرى. |
| **Hosted input contains a potential secret.** | يبدو أن في هدفك كلمة مرور أو مفتاحًا. احذفه. |
| **No eligible source in the approved scope.** | استُبعدت كل الملفات، مثلًا لأن كلًا منها يبدو أن فيه سرًا. تأكد أن في المشروع ملفات كود. |
| **AI provider temporarily unavailable** | حدثت مشكلة في خدمة الذكاء الاصطناعي. بقيت النتائج الأخرى محفوظة. أعد التحليل لاحقًا. |
| **Gateway unreachable or invalid response.** | تحقق من اتصالك بالإنترنت، ثم حاول مرة أخرى. |
| **invalid JSON response**، **empty response** | أعطى الذكاء الاصطناعي جوابًا غير سليم مرتين لجزء من المشروع. بقي الباقي محفوظًا. أعد التحليل إن كان ذلك الجزء مهمًا. |

## فتح مشروع

| الرسالة | ماذا تفعل |
|---|---|
| **Choose a supported source file or project folder.** | ليس في المجلد ملف يستطيع البرنامج قراءته. انظر [اللغات المدعومة](/reference/languages/). |
| **This file type cannot be imported.** | مثل ما سبق، لملف واحد. |
| **Choose a ZIP smaller than 8 MB.** | ملف ZIP كبير جدًا. اترك مجلدات مثل `node_modules` خارجه، أو افتح المجلد نفسه. |
| **Choose an unencrypted ZIP with UTF-8 source files.** | لملف ZIP كلمة مرور، أو فيه ملف غير محفوظ كنص UTF-8. |
| **Git could not clone this repository.** | تحقق من الرابط ومن اسم الفرع. وإن كان المستودع خاصًا، فانسخه بنفسك بـ Git وافتح المجلد. |
| **Git is unavailable or the repository clone timed out.** | ثبّت Git، أو تحقق من اتصالك. |
| **Enter an HTTPS Git URL without credentials, query, or fragment.** | استخدم رابطًا بسيطًا مثل `https://github.com/org/app.git`. |

## الاختبارات وDocker

| الرسالة | ماذا تفعل |
|---|---|
| **Install Docker Desktop to run this project's tests.** | اختياري. كل شيء آخر يعمل دونه. انظر [تشغيل اختباراتك](/guides/run-tests/). |
| **Docker is not running.** | افتح Docker Desktop وانتظر حتى يصبح جاهزًا. |
| **Tests need one download first.** | انسخ الأمر `docker pull` من الرسالة وشغّله مرة واحدة. |
| **No supported test runner detected.** | ليس في المشروع اختبارات يعرف البرنامج كيف يشغّلها. |
| **Unsupported requirement** | في `requirements.txt` سطر ليس اسم حزمة بسيطًا مع إصدار، مثل رابط أو مسار. |
| **Approve at most 60 packages per environment.** | القائمة أطول مما يقبله البرنامج. جهّز صورتك الخاصة واضبط `ISLAM_PYTHON_TEST_IMAGE`. |

## ربط مجلد

| الرسالة | ماذا تفعل |
|---|---|
| **Use an absolute folder path** | اكتب المسار الكامل، مثل `D:\Projects\shop`. |
| **Folder not found** | المجلد غير موجود. تحقق من الكتابة. |
| **A drive or filesystem root cannot be linked.** | اختر مجلد المشروع نفسه، لا قرصًا كاملًا. |
| **Choose a project folder, not your home folder** | مثل ما سبق، لمجلدك الشخصي. |
| **Network shares cannot be linked.** | انسخ المشروع إلى مجلد على هذا الحاسوب. |
| **Link the real folder, not a junction or symbolic link.** | استخدم المسار الذي تعرضه الرسالة. |
| **This folder overlaps linked project** | مجلد داخل هذا المجلد أو حوله مرتبط من قبل. ألغِ ربط ذلك المجلد أولًا. |

## الحفظ والتراجع

| الرسالة | ماذا تفعل |
|---|---|
| **This project is a snapshot only.** | فُتح المشروع كنسخة. [افتح المجلد مع الحفظ](/guides/save-fixes/). |
| **The linked folder was moved or replaced. Link it again.** | نُقل المجلد أو استُبدل. افتحه مرة أخرى من مكانه الجديد. |
| **Only a completed, verified run can be written to disk.** | لم ينتهِ التحليل، أو فشل فحص. افتح **Checks** (الفحوصات) لتعرف السبب. |
| **appeared on disk after the preview**، **no longer exists on disk** | تغيّر المجلد. اقرأه من جديد وأعد التحليل. |
| **is not an eligible source or test file.** | البرنامج [لا يكتب هذا النوع من الملفات](/guides/save-fixes/#files-that-are-never-written). صدّر ملف patch وطبّقه بنفسك. |
| **Protected path: …** | أنت حميت هذا الملف. انظر [قواعد المشروع](/guides/project-rules/#protect-a-file). |
| **The rules of one project can hold 3,000 characters together.** | احذف قاعدة أو اختصرها، ثم أضف الجديدة. |
| **Project decisions or the link changed. Create a new preview.** | تغيّرت القواعد أو تغيّر الربط. اضغط **Preview changes** (معاينة التغييرات) مرة أخرى. |
| **An earlier disk change was interrupted.** | انقطع حفظ سابق. استخدم [الاسترجاع](/guides/undo-save/#after-an-interruption). |
| **Pair this dashboard for disk actions.** | احصل على رمز قصير بالأمر `islam space orchestrator workspace pair` واكتبه في الصفحة. |
| **That pairing code is invalid, used or expired.** | الرمز القصير خاطئ أو مستخدم أو منتهٍ. اطلب رمزًا جديدًا بالأمر نفسه. |
| **Too many attempts.** | محاولات كثيرة. انتظر خمس دقائق، ثم اطلب رمزًا جديدًا. |

## التحليلات والأوامر الأخرى

| الرسالة | ماذا تفعل |
|---|---|
| **No runs yet.** | لا توجد تحليلات بعد. ابدأ واحدًا بالأمر `islam space orchestrator run --repo ./my-project`. |
| **That run ID prefix matches multiple runs.** | تبدأ عدة تحليلات بهذه الأحرف. اكتب أحرفًا أكثر من المعرّف. |
| **This run has no proposed changes.** | لا يوجد ما يُصدَّر. لم يغيّر الوكلاء شيئًا. |
| **Could not start dashboard.** | ربما يستخدم برنامج آخر المنفذ. جرّب `islam server start --port 9100`، أو اقرأ `islam server logs`. |
| **Snapshot changed. Create a new mission.** | تغيّر المشروع بعد إنشاء الخطة. أنشئ خطة جديدة. |

رسالتك ليست هنا؟ [اطلب المساعدة](/project/help/).
