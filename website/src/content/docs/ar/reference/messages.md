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
| **Sign in first. Run: islam login** | سجّل الدخول بالرمز الذي أُعطي لك: `islam login`. |
| **This account is blocked.** | من أعطاك الرمز أوقف الحساب. اطلب منه أن يعيد تفعيله، ثم سجّل الدخول مرة أخرى بالرمز نفسه. ويبقى الفحص المجاني يعمل. |
| **This token is not valid.** | الرمز غير صالح. انسخ الرمز كاملًا مرة أخرى دون مسافات. وإن لم ينجح، فاطلب رمزًا جديدًا. |
| **This token does not work any more.** | حُذف الحساب، أو صار له رمز جديد. اطلب الرمز الجديد. الفحص المجاني يبقى يعمل، وملفاتك تبقى على حاسوبك. |
| **This token is already used on another computer.** | يعمل الرمز على حاسوب واحد. اطلب ممن أعطاك إياه أن يفصل الحاسوب القديم. |
| **This account is waiting for the operator's approval.** | الحساب ينتظر الموافقة. انتظرها، ثم سجّل الدخول مرة أخرى. |
| **This token has expired.** | انتهت صلاحية الرمز. اطلب رمزًا جديدًا. |
| **This is an operator token.** | لصقت رمزًا مخصصًا لإدارة الحسابات. الصق رمز مستخدم. |
| **Sign in again on this computer.** | انتهت جلستك. سجّل الدخول بالرمز نفسه. |
| **This computer has no password store, so it cannot keep a token.** | ليس في النظام مخزن كلمات مرور، وهذا شائع في خوادم Linux. ثبّت واحدًا، مثل GNOME Keyring، أو استخدم الفحص المجاني. |
| **Wait for the current analysis to finish, then sign in.** | لا يمكنك تغيير الحساب أثناء التحليل. |
| **The account was changed in another window.** | تنتقل النوافذ الأخرى إلى الحساب الجديد وحدها. وإن طلبت الرسالة الانتظار، فاترك التحليل حتى ينتهي. |

## التحليلات بالذكاء الاصطناعي

| الرسالة | ماذا تفعل |
|---|---|
| **AI was not used.** | شغّل البرنامج الفحص المحلي المجاني بدل الذكاء الاصطناعي. والكلمات التي بعد هذه الجملة تذكر السبب، ويعرض `islam status` حالة حسابك. |
| **AI could not finish.** | فقد حسابك صلاحيته والذكاء الاصطناعي يعمل. الكلمات التي بعدها تذكر السبب. وقد أنجز الفحص المحلي المجاني العمل. |
| **Today's AI budget is used up.** | انتهت الميزانية اليومية. انتظر حتى منتصف الليل بتوقيت UTC، أو اطلب ميزانية أكبر. وتبقى الفحوصات المجانية تعمل. |
| **You have used all your AI runs for today.** | استخدمت كل تحليلات اليوم. انتظر، أو اطلب حدًا أعلى. |
| **You have used all your AI runs for this month.** | استخدمت كل تحليلات الشهر. انتظر الشهر القادم، أو اطلب حدًا أعلى. |
| **You have used all the AI runs of this account.** | استخدمت كل تحليلات هذا الحساب. اطلب حدًا أعلى. |
| **This account has no AI runs.** | ليس في هذا الحساب أي تحليل بالذكاء الاصطناعي. اطلب ممن أعطاك الرمز أن يرفع الحد. |
| **This account has no AI budget.** | ليس لهذا الحساب أي ميزانية. اطلب ممن أعطاك الرمز أن يرفعها. |
| **The operator has paused AI for everyone.** | الخدمة متوقفة للجميع. حاول لاحقًا. |
| **Another AI request from this account is still running.** | ما زال طلب آخر يعمل. انتظر نحو دقيقتين وحاول مرة أخرى. |
| **The AI service did not answer.** | لم تجب الخدمة. تحقق من اتصالك بالإنترنت، ثم حاول مرة أخرى. |
| **The AI service has a problem.** | في الخدمة مشكلة. حاول بعد بضع دقائق. وإن استمرت، فاسأل من أعطاك الرمز. |
| **the AI service is not available for the moment** | حدثت مشكلة في خدمة الذكاء الاصطناعي. بقيت النتائج الأخرى محفوظة. أعد التحليل لاحقًا. |
| **the AI gave an answer that cannot be used**، **the AI answer was empty or cut short** | أعطى الذكاء الاصطناعي جوابًا غير سليم مرتين لجزء من المشروع. بقي الباقي محفوظًا. أعد التحليل إن كان ذلك الجزء مهمًا. |
| **the AI suggested changes that do not fit your code** | اقترح الذكاء الاصطناعي تعديلات لا تناسب كودك، فتُركت. كودك سليم. أعد التحليل إن كان ذلك الجزء مهمًا. |
| **Nothing was sent to the AI, because the text looks like it holds a password or a key.** | لم يُرسل شيء، لأن النص يبدو أن فيه كلمة مرور أو مفتاحًا. احذفه من هدفك أو من ملفك. |
| **There is no code file here that can be sent to the AI.** | استُبعدت كل الملفات، مثلًا لأن كلًا منها يبدو أن فيه سرًا. تأكد أن في المشروع ملفات كود. |

## فتح مشروع

| الرسالة | ماذا تفعل |
|---|---|
| **There is no code here that the app can read. A code file has an ending such as .py, .js, .java or .html.** | ليس في المجلد ملف يستطيع البرنامج قراءته. انظر [اللغات المدعومة](/reference/languages/). |
| **The app does not read this kind of file** | مثل ما سبق، لملف واحد. |
| **This is a whole drive.** | اختر مجلد مشروع واحد، لا `C:\` أو `D:\`. |
| **This folder holds too much to be one project.** | اختر بداخله مجلدًا يحوي مشروعًا واحدًا. |
| **This file is not text, so there is no code to read in it.** | للملف امتداد كود، لكنه يحوي بيانات أخرى. افتح الملف الصحيح. |
| **left out** | يذكر البرنامج الملفات التي لم يقرأها والسبب، مثل **larger than 4 MB** (أكبر من 4 ميغابايت) أو **not text** (ليس نصًا) أو **unusual name** (اسم غير معتاد). وتبقى الملفات الأخرى مفتوحة. |
| **Choose a ZIP smaller than 8 MB.** | ملف ZIP كبير جدًا. اترك مجلدات مثل `node_modules` خارجه، أو افتح المجلد نفسه. |
| **This ZIP cannot be opened.** | ملف ZIP تالف أو له كلمة مرور. أنشئه من جديد دون كلمة مرور. |
| **Git could not clone this repository.** | تحقق من الرابط ومن اسم الفرع. وإن كان المستودع خاصًا، فانسخه بنفسك بـ Git وافتح المجلد. |
| **Git is not installed, or the repository took too long to arrive.** | ثبّت Git، أو تحقق من اتصالك. |
| **Use a simple link that starts with https://** | استخدم رابطًا بسيطًا مثل `https://github.com/org/app.git`. |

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
| **Only a finished analysis can be saved.** | توقف التحليل قبل نهايته. ابدأ تحليلًا جديدًا. |
| **These changes break a check that passed before** | ستجعل هذه التغييرات الكود أسوأ، لذلك لا يحفظها البرنامج. ابدأ تحليلًا جديدًا. |
| **The app never writes this kind of file** | يُترك هذا الملف وتُحفظ الملفات الأخرى. انظر [الملفات التي لا تُكتب أبدًا](/guides/save-fixes/#files-that-are-never-written). |
| **appeared on disk after the preview**، **no longer exists on disk** | تغيّر المجلد. اقرأه من جديد وأعد التحليل. |
| **is open in another program, or the app may not change it** | أغلق الملف في البرنامج الآخر، ثم احفظ مرة أخرى. لم يتغير ملفك. |
| **The app never writes in the folder of …**، **is stored in an unusual form** | انسخ التغيير بنفسك، أو صدّره كملف patch. في الحالة الثانية غيّر اسم الملف. |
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
| **Islam Space is not running** | الصفحة مفتوحة، لكن البرنامج مغلق. افتحه من جديد: `islam start`. |
| **No runs yet.** | لا توجد تحليلات بعد. ابدأ واحدًا بالأمر `islam space orchestrator run --repo ./my-project`. |
| **That run ID prefix matches multiple runs.** | تبدأ عدة تحليلات بهذه الأحرف. اكتب أحرفًا أكثر من المعرّف. |
| **This run has no proposed changes.** | لا يوجد ما يُصدَّر. لم يغيّر الوكلاء شيئًا. |
| **A bracket may be missing in …** | عدّ البرنامج أقواس هذا الملف فوجد قوسًا بلا شريك. انظر إلى السطر. قد يخطئ العدّ إن كانت في اللغة نصوص غير مألوفة. |
| **The AI corrected … after its final review** | وجد JUDGE مشكلة وأصلحها FIXER، ولم يقرأ أي وكيل هذا التصحيح الأخير. اقرأه بنفسك قبل الحفظ. |
| **No automatic check could read this code** | ليس في البرنامج فحص لهذه اللغة، لذلك تقول النتيجة **HOLD** حتى إن أحسن الذكاء الاصطناعي الإصلاح. اقرأ التغييرات، ويمكنك حفظها إن كانت صحيحة. انظر [اللغات المدعومة](/reference/languages/). |
| **The dashboard could not start.** | ربما يستخدم برنامج آخر المنفذ. جرّب `islam server start --port 9100`، أو اقرأ `islam server logs`. |
| **The saved data was damaged** | تلف ملف من ملفات البرنامج، بسبب انقطاع الكهرباء مثلًا. يبدأ البرنامج من جديد بقائمة فارغة ويحتفظ بالملف القديم، والرسالة تذكر مكانه. ولا تُمس مشاريعك. |
| **The disk is full.** | القرص ممتلئ. أفرغ بعض المساحة، ثم أعد التحليل. |
| **The app may not write in the folder where it keeps its data.** | لا يستطيع البرنامج الكتابة في مجلد بياناته. تحقق من أذونات المجلد. انظر [أين يحفظ البرنامج بياناته](/how-it-works/storage/). |
| **The project changed after this plan was made. Make a new plan.** | ملفاتك سليمة، لكن الخطة القديمة لم تعد تناسبها. |
| **This project is large. The AI agents read** | في المشروع كود أكثر مما يقرؤه الوكلاء في تحليل واحد، فيقرؤون أهم الملفات أولًا. اجعل [`ISLAM_REVIEW_BATCHES`](/reference/settings/#environment-variables) يساوي `0` ليقرؤوه كله. |
| **not run yet** | كتب الذكاء الاصطناعي اختبارًا جديدًا، لكن Docker لم يكن جاهزًا لتشغيله. انظر [تشغيل اختباراتك](/guides/run-tests/). |

رسالتك ليست هنا؟ [اطلب المساعدة](/project/help/).
