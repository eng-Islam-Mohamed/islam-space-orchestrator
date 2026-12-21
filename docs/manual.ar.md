## ابدأ هنا • خريطة النظام

أنت أمام نسخة الإصدار **0.5.0** من Islam Space Orchestrator. الغرض من هذا المرجع أن تبدأ من جهاز جديد وتصل إلى تشغيل يمكن مراجعته والتراجع عنه. يعمل هذا الملف وحده دون خادم أو اتصال بالإنترنت، وتُفتح الصور بالضغط عليها. من مربع البحث اكتب اسم أمر مثل `rotate` أو كلمة مثل «الموافقة». يرشّح البحث الفصول، ويمكنك استخدام Ctrl+F للوصول إلى كلمة داخل الفصل. استخدم زر الطباعة لحفظ نسخة PDF.

### من أنت؟

|الدور|ابدأ بهذه الخطوات|حدود صلاحيتك|
|---|---|---|
|مستخدم جديد|ثبّت البرنامج، ثم افتح التيرمينال أو الويب وجرّب مثالًا محليًا|ملفاتك وسجلك، وخدمة مستضافة إذا أعطاك المشغّل توكنًا|
|صاحب الخدمة|افتح `islam admin` على جهاز الإدارة، حدّد الميزانية، ثم أنشئ حسابًا|تحكم بالوصول والفوترة. لا تتيح اللوحة تصفح ملفات أجهزة الآخرين|
|مطوّر للمشروع|أنشئ بيئة تطوير واختبر قبل البناء|التعديل محلي. إصدار نسخة عامة يحتاج قرار نشر مستقل|

### افصل بين أربعة أشياء

1. **الحزمة** هي البرنامج المثبت على جهازك. تحتاج إلى إصدار 0.5.0. يمكن تثبيته من PyPI أو من ملف wheel ضمن حزمة التسليم.
2. **مساحة العمل** قاعدة SQLite تحتوي نسخًا مستوردة وسجل تشغيل وقرارات. الملف الأصلي على القرص يبقى منفصلًا. التعديل الذي تقبله في VS Code استثناء موضّح في فصل الإضافة.
3. **الخادم المحلي** يشغّل واجهة الويب على جهازك. عنوان 127.0.0.1 يشير إلى الجهاز الذي يفتح المتصفح. مشاركة هذا الرابط مع أحمد لن توصله إلى جهازك.
4. **بوابة الخدمة المستضافة** تتحقق من التوكن والحصة وتنفذ الطلبات الخارجية التي تختارها. إنشاء حساب فيها لا يزامن ملفاتك. الصلاحيات الإدارية مستقلة عن توكن الاستخدام.

> للتجربة الأولى اترك Hosted AI وDocker مغلقين. لا يحتاج التحليل المحلي إلى رصيد. لا يوجد زر يضمن إصلاح كل أخطاء المشروع. راجع النتائج والاختبارات قبل قبول أي تغيير.

## التثبيت والترقية • Windows وLinux وmacOS

### التثبيت من PyPI على جهاز جديد

ثبّت Python ‏3.12 أو 3.13 ثم افتح PowerShell. هذه الطريقة لا تتطلب استنساخ المستودع.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade islam-space-orchestrator==0.5.0
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\islam.exe space orchestrator
.\.venv\Scripts\islam.exe space orchestrator --web
```

الآخران طريقتان لفتح البرنامج. اخرج من التيرمينال أو افتح نافذة ثانية لتشغيل الويب. إذا فعّلت البيئة لاحقًا تكفي كلمة islam بدل المسار الكامل. مثال المتجر موجود في مستودع GitHub وحزمة التسليم.

### Windows باستخدام PowerShell

استخرج حزمة التسليم كاملة أولًا. افتح المجلد الذي يحتوي على ملف wheel ثم افتح PowerShell فيه. تأكد من توفر Python 3.12 أو 3.13. في الأمثلة اخترنا 3.13. إذا كان لديك 3.12 فقط استبدل الرقم. كل أمر في السطر التالي مستقل.

```powershell
py -0p
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .\islam_space_orchestrator-0.5.0-py3-none-any.whl
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pip show islam-space-orchestrator
.\.venv\Scripts\islam.exe space orchestrator --help
```

ابحث عن `Version: 0.5.0` وعن `No broken requirements found`. إن ظهرت أخطاء اتصال فالتثبيت الأول يحتاج تنزيل الاعتماديات. لتعمل الأوامر القصيرة في بقية الدليل، فعّل البيئة في نافذتك الحالية.

```powershell
.\.venv\Scripts\Activate.ps1
Get-Command islam -All
islam space orchestrator run --help
```

إذا منع Windows تشغيل سكربت التفعيل، لا تغيّر سياسة نظامك لأجل الدليل. استخدم المسار الكامل إلى `islam.exe` مكان كلمة `islam` من أي نافذة. إذا ظهر أمر قديم باسم `Islam.cmd`، تحقّق من أول نتيجة في Get-Command. وجود `--all` و`--pipeline` في مساعدة run دليل على تشغيل النسخة الجديدة. لا تحتاج إلى إزالة النسخة السابقة.

### Linux وmacOS

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ./islam_space_orchestrator-0.5.0-py3-none-any.whl
python -m pip check
islam space orchestrator --help
```

يحتاج حفظ التوكن إلى مخزن اعتماد يعمل على النظام. اختُبر المحرك على Windows وUbuntu داخل WSL. لم تُختبر خطوات macOS أو حفظ توكن حقيقي على Linux.

### طريقة المطوّر من المصدر

من المجلد الذي يحتوي `pyproject.toml`، شغّل الأوامر التالية في بيئة افتراضية. التثبيت القابل للتحرير يعني أن التعديلات على ملفات Python ستصبح متاحة في التشغيل التالي. تجنب تشغيل الاختبارات على بيانات حسابك.

```powershell
python -m pip install -e ".[dev]" build twine
$env:ISLAM_ORCHESTRATOR_HOME = Join-Path $env:TEMP ("isotest-" + [guid]::NewGuid())
python -m pytest -q
python -m build
python -m twine check --strict dist/*
```

تغيير مسار التخزين لا يعزل مخزن الاعتماد. استخدم اختبارات ببدائل محلية. إعادة فتح PowerShell تعيد متغيرات الجلسة إلى إعدادات الجهاز.

### الرجوع إلى النسخة المنشورة سابقًا

أوقف الخادم وأغلق البرنامج ثم انسخ مجلد بياناتك أثناء توقفه. جرّب الإصدار السابق في بيئة أخرى مع مسار بيانات منفصل. يمكن الرجوع لنسخة البيانات القديمة من النسخة الاحتياطية. لا تفتح سجلًا جديدًا بأداة أقدم وتفترض أنها تفهم كل حالاته.

```powershell
py -3.13 -m venv .venv-old
.\.venv-old\Scripts\python.exe -m pip install islam-space-orchestrator==0.2.0
```

## تجربة متكاملة • من أول ملف إلى التراجع

أنشئ مجلدًا جديدًا للتجربة. اختَر اسمًا غير مستخدم. ينشئ المثال ملف Python ينقصه رمز النقطتين بعد تعريف الدالة. لا تنفّذه مباشرة. نريد قياس قدرة البرنامج على كشفه في نسخة منفصلة.

```powershell
mkdir iso-lesson
cd iso-lesson
"def total(values)`n    return sum(values)" | Set-Content -Encoding ascii invoice.py
islam space orchestrator run --repo ./invoice.py --all --dry-run
islam space orchestrator run --repo ./invoice.py --all
islam space orchestrator projects
islam space orchestrator history --limit 5
```

يعرض الأمر الأول الخطة فقط. أمر التنفيذ التالي يضيف نسخة للمشروع. في جدول المشاريع انسخ **Project ID**. في سجل التشغيل انسخ **Run ID**. قد تظهر معرفات مختلفة لكل استيراد. في بقية الدليل استبدل `PROJECT_ID` و`RUN_ID` و`MISSION_ID` و`MEMORY_ID` بالقيم الحقيقية دون علامات إضافية.

```powershell
islam space orchestrator status RUN_ID
islam space orchestrator patch RUN_ID -o total.patch
islam space orchestrator report --run-id RUN_ID --html -o total.html
islam space orchestrator gate --run-id RUN_ID --min-score 80
islam space orchestrator --web --result RUN_ID
```

افتح التقرير وابحث عن التغيير في تعريف الدالة. راجع فحص النسخة الأصلية وفحص المقترح. أغلق واجهة الويب واضغط Ctrl+C في النافذة التي تشغلها قبل متابعة الأوامر، أو افتح نافذة أخرى بالبيئة نفسها.

```powershell
islam space orchestrator apply RUN_ID
islam space orchestrator projects
Get-Content .\invoice.py
islam space orchestrator rollback RUN_ID
```

يزداد رقم المراجعة عند التطبيق وعند التراجع، بينما يظل ملف invoice.py الأصلي دون تغيير. إذا طُبقت مراجعة لاحقة فلن يسمح النظام بتراجع قد يمحوها. لا تنفّذ التراجع مرتين. إذا أردت اعتماد الإصلاح فعليًا في مستودعك، راجع ملف patch في محررك أو انقل التغييرات يدويًا إلى فرع عمل، ثم شغّل اختباراته المعتمدة.

## المستخدم • التوكن والخصوصية والخروج

### التفعيل لأول مرة

يحصل المستخدم على توكن شخصي من الأدمن. احفظه في مكان خاص. لا تكتبه ضمن الأمر ولا تضعه في ملف المشروع أو في لقطة شاشة. أدخله في السؤال المخفي الذي يظهر بعد تشغيل login من نافذة تفاعلية.

```powershell
islam space orchestrator login
islam space orchestrator usage
```

عند النجاح ترى اسم الحساب وعدد العمليات المستخدمة من الحصة. التوكن المطلوب توكن مستخدم. توكن المشغّل لا يعمل لتشغيل الذكاء الاصطناعي. إذا كنت صاحب المنصة وتريد تجربة التحليل المدفوع، أنشئ لنفسك مستخدمًا عاديًا واحتفظ باعتماد الإدارة منفصلًا.

### أين تذهب مشاريعي؟

الحفظ الافتراضي على Windows في `%LOCALAPPDATA%\IslamSpaceOrchestrator`. وعلى الأنظمة الأخرى يستخدم `XDG_STATE_HOME` أو `$HOME/.local/state` ثم اسم التطبيق. قد يضبط مشغّل مخصص مسارًا مختلفًا. قاعدة البيانات الرئيسية اسمها `workspace.sqlite3`. قد توجد ملفات WAL مرافقة. انسخ المجلد كاملًا بعد الإغلاق.

في النسخة المحلية الحالية، تسجيل الدخول ينقل المؤشر إلى `profiles/USERNAME` تحت مجلد البيانات. يحتفظ وضع الزائر بالمساحة القديمة. لا تُنقل مشاريع سابقة تلقائيًا إلى أول حساب يسجل الدخول. أعد استيراد ملفاتك يدويًا عند الحاجة. إذا وجدت سجلًا قديمًا في مساحة الزائر فهذا لا يعني أنه نُشر للعامة. عند ترقية نسخة تحتفظ بتوكن سابق أغلق الجلسات وسجّل الدخول مجددًا لتفعيل ملف الحساب المحلي.

> الفصل المحلي تنظيم للبيانات داخل التطبيق. من يملك صلاحية قراءة ملفات حساب Windows نفسه قد يقرأ المجلدات. للأشخاص الذين لا تثق بهم استخدم حسابات نظام منفصلة. لا تشارك جلسة الأدمن.

### كيف أخرج وأعود؟

- `Q` أو `0` يغلق التيرمينال التفاعلي. يبقى التوكن محفوظًا.
- إغلاق تبويب الويب لا يوقف بالضرورة العملية. أوقف التشغيل المباشر بـ Ctrl+C أو الخلفي بأمر stop.
- قبل تبديل الحساب أوقف خدمة الخلفية وأغلق الجلسات الأخرى. تسجيل الخروج يغلق جلسة الجهاز على الخادم إن اتصل به، ثم يزيل اعتماد الاستخدام من الجهاز. عند ظهور تحذير يفيد بتعذر التأكيد، اطلب من المشغّل فصل الجلسة. لا يُلغي التوكن في الخادم ولا يحذف السجل.
- إذا كان لديك 5 من 20 ثم عدت في يوم UTC نفسه بالتوكن الساري، يبقى الاستهلاك 5. إذا غيّر الأدمن التوكن استخدم البديل. لا تتغير هوية الحساب بتغييره.
- يبقى التوكن دون انتهاء افتراضيًا حتى يعيّن المشغّل expiry أو يبطله. الحظر مؤقت، والإبطال يُنهي صلاحية التوكن. تدوير التوكن أو الخروج لا يستعيد الأموال المصروفة.

```powershell
islam server status
islam server stop
islam space orchestrator logout
```

إذا لم تكن الخدمة تعمل لا حاجة إلى stop. لإزالة البرنامج من بيئتك الحالية بعد الخروج شغّل `python -m pip uninstall islam-space-orchestrator`. لا يحذف ذلك البيانات المحلية تلقائيًا.

## التيرمينال التفاعلي • كل مفاتيح التحكم

```powershell
islam space orchestrator
islam space orchestrator --no-motion
islam space orchestrator --text-art
islam space orchestrator --import "D:\Projects\shop"
islam space orchestrator --result RUN_ID
```

اختر سطرًا واحدًا حسب غرضك. اضغط Enter أو Esc لتجاوز المقدمة. كبّر النافذة لتحصل على مساحة كافية. يعتمد عرض الصور على دعم الطرفية لـSixel. عند ظهور رموز غريبة استخدم وضع النص. يمكن أن يظهر مثال Signal Lab في السجل عند بدء مساحة فارغة، لكنه لا ينقل ملفات مالك التطبيق.

|المفتاح|الشاشة|ماذا تفعل؟|
|---|---|---|
|1|Run Analysis|اختر المشروع والمسار. اكتب هدفًا عند الحاجة، ثم أكّد التنفيذ. للمسار المخصص اختر Custom Pipeline واكتب أسماء المراحل بفواصل أو مسار JSON ينتهي بـ .json.|
|2|Agents|راجع نشاط المراحل في التشغيل الحالي. ركّز على الحالة والأدلة عند اختلاف النتائج.|
|3|Repository|استورد مسار ملف أو مجلد أو Git عبر HTTPS، أو اختر نسخة موجودة. استخدم CLI أو الويب لاستيراد ZIP.|
|4|Reports|راجع خلاصة النتائج. لتقرير مستقل استخدم report أو زر التصدير في الويب.|
|5|Run History|اختر تشغيلًا سابقًا من القائمة وافتحه. لا تعِد استيراد المشروع لقراءة نتيجته.|
|6|Settings|فعّل أو أوقف Hosted AI واختبارات Docker للجلسة. الوضع الافتراضي محلي.|
|7|Code Studio|أدخل امتداد الملف الصحيح، اختر المسار واكتب الكود. F5 أو Ctrl+Enter للتشغيل وEsc للإغلاق.|
|B|Browser|يفتح لوحة الجلسة الحالية في المتصفح. أبقِ التيرمينال مفتوحًا.|
|D|Diff|يعرض فرق التعديلات عند وجودها.|
|Esc|Cancel|يُغلق الحوار المفتوح، أو يطلب الإلغاء عند حد المرحلة التالية أثناء التشغيل.|
|Q أو 0|Exit|يُغلق الواجهة. اخرج من محرر النص أولًا.|

استخدم Tab للوصول للحقل التالي وShift+Tab للرجوع والأسهم للتنقل وEnter للاختيار وSpace لمربع التفعيل. عند تحرير الكود تُعامل الأحرف كجزء من النص. لا تفترض أن كل إصلاح محلي يولّد ملف اختبارات. مسار tests المستقل يبني فحص تركيب Python حيث يمكن.

<!-- @image terminal -->

## المدخلات • الملفات والمجلدات وGit

```powershell
islam space orchestrator run --repo "./src/app.py"
islam space orchestrator run -r "D:\Projects\متجر تجريبي"
islam space orchestrator run --repo "./release.zip"
islam space orchestrator run --repo "https://github.com/OWNER/REPO.git" --ref main
islam space orchestrator run --project PROJECT_ID --workflow review
```

- كل استيراد عبر `--repo` يُنشئ نسخة جديدة. استخدم `--project` للعودة إلى نسخة سبق حفظها وقراراتها. عند عدم تحديد أيهما يكون المجلد الحالي مصدر التشغيل. افحص موضعك قبل التشغيل.
- `--ref` لفرع أو وسم مستودع HTTPS فقط. لا تضع توكنات في عنوان المستودع. يحتاج الاستيراد عبر Git إلى Git واتصال متاح.
- اللغات الأساسية Python وJavaScript وTypeScript وJava وC. تشمل ملفات الدعم JSON وTOML وYAML وMarkdown وTXT وXML وملفات بناء محددة. وجود ملف دعم لا يعني أن له محللًا كاملًا.
- تُرسل ملفات المصدر المؤهلة على دفعات مدفوعة. يمكن تحديد سقف إضافي للمهمة عبر --calls. لا يوجد سقف عددي ثابت لملفات المجلد المحلي. يتوقف الحجم العملي على الذاكرة المتاحة. تظل حماية رفع الأرشيف والبيانات الحساسة مفعّلة.
- عند لصق كود جديد استخدم `example.py` أو `main.c` أو `App.java` أو `view.ts`. الامتداد يحدد كيفية التعامل مع الملف. لا ترفع مفاتيح أو بيانات عملاء أو سجلات خاصة.

## الويب • من الاستيراد إلى الأدلة

```powershell
islam space orchestrator --web
islam space orchestrator --web --port 9070 --no-browser
```

السطر الثاني يطبع الرابط دون فتح المتصفح. افتح `http://127.0.0.1:9070` على الجهاز نفسه. استخدام منفذ ثابت يساعد على الاحتفاظ بتفضيلات المتصفح والقوالب التي تعتمد على عنوان الموقع. يعمل زر B من التيرمينال بالطريقة نفسها ضمن الجلسة الحالية.

### شريط التنقل

- من اسم المشروع اختر Switch workspace لتبديل النسخة. استخدم Ctrl+K أو Cmd+K للبحث السريع بين الشاشات والمشاريع والتشغيلات. زر الشمس أو القمر يبدل السمة.
- **Import project** يفتح خمس طرق. Local path يقرأ المسار المحلي، Files يختار ملفات، Git repository يطلب رابط HTTPS وفرعًا اختياريًا، ZIP archive يرفع أرشيفًا، وWrite code يبدأ بمحرر نص واسم ملف. اختر Import workspace أو Create workspace.
- **Code Studio** يعرض قائمة ملفات النسخة. اختر ملفًا، عدّل النص، أضف ملفًا عبر Add file ثم اضغط Save revision. راقب رقم المراجعة. احفظ قبل الانتقال إلى تشغيل جديد حتى لا تحلل نسخة قديمة.
- **Settings** يحفظ تفضيلات المتصفح. تفعيل Hosted AI لا يسجّل الدخول، لذا نفّذ login أولًا من التيرمينال. لا يعمل تفعيل اختبارات Docker على تثبيت Docker تلقائيًا.
- **Overview** يعرض الهدف والمراحل والمدة والملفات والفحوصات. اضغط New run، ثم حدد المسار والهدف والتفضيلات. حقل Custom agents يتقدم على الاختيار العادي إذا ملأته. اتركه فارغًا للمسار المعتاد. اضغط Start run.
- أثناء التنفيذ اضغط على مرحلة لتصفية أحداثها ثم All events للعودة. بدّل بين Timeline وOrbit view. استخدم Cancel run لإيقاف جدولة العمل الآتي. لا يلغي الإيقاف كلفة طلب سبق إرساله.
- أسفل التشغيل توجد Findings للملاحظات وProposed changes لفرق الكود وChecks للفحوصات. يعرض Download patch ملف الفرق. استخدم Apply to workspace للتطبيق وRollback workspace change للتراجع عن آخر تطبيق صالح. لا تتوقع وجود هذه الأزرار عند غياب تغييرات.
- **Run History** يعيد فتح تشغيل سابق. قد تختلف نسخة الكود الحالية عن نسخة التقرير التاريخي. التعديلات اللاحقة تتطلب تشغيلًا جديدًا.
- **Project Map وPipeline وMissions وMemory** لها فصول مستقلة في هذا الدليل.

<!-- @image workspace -->

## جميع الوكلاء • الاختيار والتوازي

### ما الفرق بين all وmodel وfull؟

|الخيار|ما يفعله|ما تحتاجه|
|---|---|---|
|`--all`|يختار خطة التشخيص والإصلاح الشاملة|يمكن تشغيلها محليًا مع تخطي المراحل التي تتطلب الاستضافة|
|`--model`|يسمح بإرسال كود مختار للخدمة المستضافة|توكن مستخدم ساري واتصال وحصة وميزانية|
|`--full`|يطلب تنفيذ الاختبارات المعزولة المدعومة|Docker يعمل وصور واعتماديات محملة|
|`--dry-run`|يُظهر الخطة قبل استيراد المصدر والتنفيذ|لا يتحقق من وجود الملف ولا يشغّل النموذج|

```powershell
islam space orchestrator run -r ./shop --all --dry-run
islam space orchestrator run -r ./shop --all
islam space orchestrator run -r ./shop --agents architecture,performance
islam space orchestrator run -r ./shop --workflow tests
```

**السطران التاليان قد يستهلكان الرصيد عند تنفيذهما.** لا تحتاج لتنفيذهما لتعلم الواجهة.

```powershell
islam space orchestrator run -r ./shop --all --model
islam space orchestrator run -r ./shop --all --model --full --goal "Review checkout correctness and preserve existing public APIs"
```

لا تجمع أكثر من خيار من `--all` و`--workflow` و`--agents` و`--pipeline`. تستخدم الأسماء الإنجليزية الصغيرة في CLI. الترتيب في قائمة المراجعات يعبر عن أولوية الجدولة، أما إلزام مرحلة بانتظار أخرى فيُحدد بالعلاقات في Pipeline.

|المسار|وظيفته|
|---|---|
|repair|المراجعات الأربع ثم الإصلاح والتحقق. تستفيد الخطة المستضافة من توليد الاختبار والحكم. الإصلاح المحلي محدود، ومنه تصحيح النقطتين المفقودتين بدالة Python.|
|review|أربع مراجعات دون طلب تعديل.|
|security|مراجعة دفاعية لأنماط تحتاج تحققًا يدويًا. النتيجة لا تثبت وجود مشكلة قابلة للاستغلال أو خلو المشروع منها.|
|performance|ملاحظات عن مواضع تستحق القياس. لا تعتبرها نتائج قياس سرعة فعلية.|
|architecture|خريطة الاستيراد والدورات بين الوحدات.|
|tests|اقتراح اختبارات. محليًا يولد فحص تركيب Python. التنفيذ الفعلي للحزمة يحتاج مشغّلًا مناسبًا.|

يضيف المحرك intake وverify تلقائيًا عند اختيار وكلاء. المراجعات المحلية المستقلة تعمل بدفعات، عاملان افتراضيًا وأربعة كحد أقصى للمجموعة المشتركة. يُجمع الناتج حسب ترتيب الخطة. تظل طلبات AI متسلسلة ضمن التشغيل. قد ترى ملاحظات أخرى في تقييم الجودة حتى لو طلبت مرحلة واحدة لأن تقييم الجودة يفحص النسخة ككل. يُفصل الحكم النصي عن نتيجة Gate المحسوبة.


## محرر Pipeline • بناء خطة مخصصة

يفيد المحرر عندما تريد إعادة استخدام الترتيب نفسه في عدة مراجعات. افتح مشروعًا ثم Pipeline. ابدأ بقالب **quick** للمراجعة و**full** للمسار الشامل أو **tests** لتوليد الاختبارات. كلمة full داخل المحرر اسم قالب فقط. تشغيل فحوصات Docker من CLI يحتاج الخيار `--full`.

1. حدد العقدة من الصف. غيّر موضعها بسحبها فوق صف آخر أو بالزرين Move. يمكن استخدام Tab ثم Enter أو Space. ترتيب العرض وحده لا يجعل المراحل متسلسلة.
2. اختر مرحلة من قائمة Add stage ثم أضفها. من Depends on اربط كل عقدة بمخرجات سابقة. إذا أزلت عقدة راجع ما يعتمد عليها. لا يضيف البرنامج اتصالًا بديلًا من تلقاء نفسه.
3. ابدأ بعقدة intake بلا آباء. اجعل المراجعات تعتمد عليها. اجعل repair ينتظر المراجعات، ثم tests بعد repair إن وجد، ثم verify بعد كل الفروع. أضف judge بعد verify إن أردت تقييمًا مستضافًا. لا تُكرر المرحلة نفسها، ولا ترسم حلقة.
4. اختر Run condition. شرط always للتنفيذ المعتاد. findings يتطلب وجود ملاحظات سابقة وclean يتطلب عدم وجودها، وهما للإصلاح وتوليد الاختبارات بعد مراجعة. tests_failed وquality_below للحكم فقط بعد التحقق، والعتبة هنا 80. إذا كانت المرحلة غير متاحة يظهر تخطٍّ. لا يتيح الحقل كتابة سكربت.
5. اكتب اسمًا، حدد Workers من 1 إلى 4 وAttempts من 1 إلى 3. العدد الأخير **يشمل المحاولة الأولى**. تُعاد المحاولة عند وجود تغيير وفشل فحص وإمكانية اقتراح تصحيح. لا تُحل مشكلة غياب Docker بتكرار الإصلاح.
6. اضغط Validate plan. يعيد الخادم ترتيب الاعتماديات ويتحقق من صحة الأسماء والمراجع والحدود. صحح أي رسالة قبل التنفيذ. Undo وRedo للتراجع عن تحرير الرسم، وهما منفصلان عن التراجع عن تطبيق الكود.
7. Save version يحفظ حتى 12 نسخة لهذا المشروع في تخزين المتصفح على العنوان الحالي. Export JSON للنسخ الدائم والمشاركة. Import JSON يعيد التحقق. لا تضع بيانات سرية في اسم الخطة.
8. Start run ينفذ الخطة المحفوظة في المحرر. يتطلب الوضع المستضاف اختيارًا واضحًا. راجع شريط المراحل والنتائج في Overview. إذا عدلت الخطة فراجعها مجددًا.

<!-- @image pipeline -->

### مثال يُحفظ باسم focused-review.json

```json
{
  "schema_version": 1,
  "name": "focused-review",
  "mode": "local",
  "max_parallel": 2,
  "max_attempts": 2,
  "nodes": [
    {"id":"scan","stage":"intake","needs":[]},
    {"id":"arch","stage":"architecture","needs":["scan"]},
    {"id":"speed","stage":"performance","needs":["scan"]},
    {"id":"checks","stage":"verify","needs":["arch","speed"]}
  ]
}
```

```powershell
islam space orchestrator run --pipeline focused-review.json --dry-run
islam space orchestrator run --project PROJECT_ID --pipeline focused-review.json
```

في ملف وضعه hosted يجب أيضًا تمرير `--model` عند المعاينة والتنفيذ. ملف محلي مع --model يُرفض لتجنب إرسال كود خلافًا للخطة. id اسم العقدة داخل الرسم، وstage نوع المرحلة. تشير needs إلى معرّفات العقد. يمكن إضافة optional بقيمة true لمراجعة اختيارية، وهو لا يتجاوز حدود الوصول والميزانية.

## المدير المخطط • من الهدف إلى الخطة

ابدأ بمشروع وارد بالفعل. اختَر معرّفه من projects. جرّب هدفين على المشروع نفسه وقارن الخطة. تخطيط الخدمة هنا قائم على قواعد محلية ويستخدم الكلمات المفتاحية باللغة العربية أو الإنجليزية، وليس فهمًا عامًا لكل طلب هندسي.

```powershell
islam space orchestrator plan PROJECT_ID "مراجعة أداء الدفع" --output speed.json
islam space orchestrator plan PROJECT_ID "توثيق بنية المشروع" --output docs.json
islam space orchestrator run --project PROJECT_ID --pipeline speed.json
```

يعرض المخطط سبب الاختيار وملفات تركيز مرشحة من الرموز والمسارات، وإصدار النسخة وقرارات محلية معتمدة. هدف الأداء يختار البنية والأداء، والتوثيق يختار البنية والمراجعة، والاختبارات تختار المراجعة والاختبار. عند غياب تطابق يقترح المسار الشامل. الملف الصادر يحتوي الخطة. مرّر الهدف مجددًا عبر `--goal` عند تشغيل JSON إن أردت إيصاله للتنفيذ.

لا يخصم أمر plan من الحصة. خيار --model في **plan** ينشئ خطة مستضافة للتنفيذ اللاحق. التكلفة في المعاينة المحلية صفر. القيمة null للمستضافة تعني أن السعر غير متاح، وليس أن التنفيذ مجاني. ملفات التركيز توصية ولا تضمن حصر الإرسال بهذه الملفات. لتحديد نطاق البيانات استورد الملفات التي توافق على تحليلها وحدها.

## خريطة العلاقات • Graph وGraphify

افتح Project Map. يظهر الملف المختار في الوسط، وعلى اليسار الملفات التي تعتمد عليه، وعلى اليمين الملفات التي يستخدمها. اعتمد على تسمية المصدر والهدف في Evidence إذا بدا اتجاه الخط غامضًا. تعرض الخريطة عينة محدودة من الجيران كي تبقى مقروءة.

<!-- @image map -->

- ابحث باسم ملف أو دالة أو لغة أو جزء من مسار المجلد ثم اضغط Enter. تعرض الصفحة 40 اسمًا في الدفعة. استعمل Previous وNext للتنقل.
- حدد عمق الأثر من 1 إلى 5 وأعد البحث. المستوى الأول للمستورد المباشر. المستوى الثاني يضيف من يعتمد عليه. في المثال ينادي checkout وحدة payment التي تستخدم price.
- اختر ملفًا بزر من القائمة أو عقدة من الرسم. استخدم + و− للتكبير والتصغير واسحب الخلفية للتحريك. Fit يعيد المشهد.
- لوحة Symbols تفتح المصدر عند السطر المحدد. Open source ينتقل لبداية الملف. احفظ تغييرات Code Studio قبل التنقل.
- روابط import المحلولة مستخرجة من ملفات النسخة. روابط call تقديرية. تسجيل unresolved يعني أن المحلل لم يحسم الهدف. يستخدم Python محلل AST. تستخدم JavaScript وTypeScript وTSX وJava وC محللات Tree-sitter. يقرأ المحلل الكود دون تشغيله، ويفصل التعريفات عن التعليقات النصية. تظهر عبارة Partial parse إذا لم يتمكن المحلل من قراءة البنية كاملة. قد تغيب روابط ديناميكية أو عبر مشاريع مختلفة. تسجيل اعتماد ملف اختبار لا يثبت تغطية سطر بعينه.

```powershell
islam space orchestrator graph PROJECT_ID
islam space orchestrator graph PROJECT_ID --query payment --depth 3
islam space orchestrator graph PROJECT_ID --focus price.py --depth 4
islam space orchestrator graph PROJECT_ID --offset 40
```

تؤثر --query في قائمة البحث، و--focus يحدد الملف المستهدف بدقة. تظهر cycles لدورات الاستيراد. تحتفظ الفهرسة المحلية بنتائج تحليل الملفات حسب بصمة المحتوى والمسار، وتُراجع الروابط عند تغيير المجموعة. إن كانت لديك أداة Graphify محلية وملف إخراج متوافق، استخدم الأمر التالي لإضافة رموز AST للمشاهدة في هذا الطلب. لا يُرفع الملف ولا يُدمج دائمًا في قاعدة المشروع. لا يحتاج المستخدم العادي إلى Graphify.

```powershell
islam space orchestrator graph PROJECT_ID --graphify ./graphify-out/graph.json --focus payment.py
```

### كيف تقرأ أثر تعديل دالة؟

في المثال يعرّف catalog.ts الدالة price ويستوردها cart.ts. افتح Project Map، ابحث عن price ثم افتح الملف. تعرض الجهة اليسرى المستهلكين وتعرض الجهة المقابلة اعتماديات الملف. انتقل إلى السطر من زر اسم الدالة. افحص Possible tests لاختيار اختبارات مرشحة، ثم شغّلها للتأكد. الاستدعاء عبر متغير متغير القيمة أو وجود تعريفين متشابهين قد يظل غير محسوم. لا تستخدم عدد الارتباطات كرقم تغطية.

<!-- @image syntax -->

## Memory • قرارات المشروع وحماية الملفات

الذاكرة قرارات منظمة يكتبها المستخدم. لا تحفظ محادثة سرية ولا تُرسل نص القرارات آليًا إلى مزود خارجي. افتح Memory وابحث عن نوع القرار الصحيح.

|النوع|معناه|
|---|---|
|rule|توجيه محلي معتمد يظهر عند التخطيط، مثل استخدام السنتات في الحسابات. لا يضمن تطبيق قاعدة مكتوبة بلغة طبيعية.|
|protect|مسار نسبي مثل payment.py أو payments. يمنع حفظ تعديل محمي أو تطبيقه أو التراجع عنه ما دامت القاعدة مفعلة. اسمح بالتغيير فقط بعد مراجعة القاعدة.|
|note|ملاحظة غير مثبتة. استخدم Pin إذا أردت أن تظهر في التخطيط.|
|suggestion|اقتراح ينتظر موافقة المستخدم. لا تمنحه سلطة تغيير الكود من تلقاء نفسه.|

اكتب القرار في الحقل. يمكنك ترك الانتهاء فارغًا أو تحديد وقت مستقبلي مع منطقة زمنية. Save decision للحفظ، Edit للتعديل ثم احفظ ثانية، Pin للاعتماد، Forget للنسيان، وExport decisions لتصدير JSON. تعامل مع نسخة التصدير كبيانات خاصة. تعديل الملاحظات بعد التخطيط قد يتطلب إنشاء مهمة جديدة.

<!-- @image memory -->

```powershell
islam space orchestrator memory PROJECT_ID
islam space orchestrator memory PROJECT_ID --action add --kind protect --text "payments"
islam space orchestrator memory PROJECT_ID --action add --kind note --text "Review currency rounding" --expires 2030-12-31T23:59:00Z
islam space orchestrator memory PROJECT_ID --action pin --key MEMORY_ID
islam space orchestrator memory PROJECT_ID --action edit --key MEMORY_ID --kind rule --text "Use integer cents"
islam space orchestrator memory PROJECT_ID --action forget --key MEMORY_ID
```

استخدم معرّف الملاحظة المراد تغييرها. عند تحرير قاعدة حماية أعد تحديد النوع protect والمسار الصحيح. التعديل يستبدل الإعداد السابق بما فيه الانتهاء. حماية المسار تخص مخزن التطبيق ولا تمنع التعديل المباشر في محرر خارجي. لا تستعملها وحدها لحجب كود عن خدمة مستضافة.

## Missions • التخطيط والموافقة والاستئناف

المهمة تربط هدفًا بمشروع محدد ومراجعته وخطته وسجل قراراته. لا تبدأ بمجرد الكتابة. بعد إنشاء الخطة راجع المقترح ثم وافق عليه. لاحظ الفرق بين **قبول الخطة** لتشغيل التحليل و**قبول التغييرات** لتعديل نسخة العمل.

<!-- @image mission -->

### اختر طريقة التنفيذ

- **analysis** يختار مسارًا من الهدف. النطاق هو النسخة الحالية. يمكن اختيار Hosted AI. لا تخوّل المهمة تعديل خادم خارجي أو نشر مشروع.
- **inventory** قالب محلي ينشئ WORKSPACE.md بفهرس المسارات. إذا كان الملف موجودًا يتوقف لحمايته.
- **notifications** قالب محلي يضيف notifications.py وtests/test_notifications.py وNOTIFICATIONS.md. صندوق وارد Python داخل الذاكرة يفصل الرسائل بمُعرّف مستخدم. على التطبيق المضيف التحقق من الهوية. لا يضيف واجهة كاملة ولا مخزنًا دائمًا ولا يرسل إشعارات حقيقية. إن احتوى المشروع أسماء متعارضة يُرفض القالب.

### تمرين من التيرمينال

```powershell
islam space orchestrator mission PROJECT_ID --action create --goal "Add an in-memory inbox" --recipe notifications --pause
islam space orchestrator mission PROJECT_ID
islam space orchestrator mission PROJECT_ID --action approve --key MISSION_ID
islam space orchestrator mission PROJECT_ID --action resume --key MISSION_ID
islam space orchestrator status RUN_ID
islam space orchestrator patch RUN_ID
islam space orchestrator apply RUN_ID
islam space orchestrator rollback RUN_ID
```

تحصل من create على id للمهمة. تعطيك الموافقة run_id للتشغيل. في وضع pause تُحفظ النسخة المقترحة قبل التحقق. يُكمل resume التحقق من تلك النسخة نفسها في الوضع المحلي. في تشغيل عادي، resume يقرأ الحالة ويحدّث سجل المهمة دون تكرار طلب مدفوع. عند انقطاع إرسال غير مؤكد راجع الأدلة أولًا. لا يضمن النظام استئنافًا تلقائيًا عند أي سطر بعد تعطل مفاجئ. لا يقبل pause مع وضع مستضاف.

### تعديل الخطة أو رفضها

```powershell
islam space orchestrator mission PROJECT_ID --action edit --key MISSION_ID --pipeline focused-review.json
islam space orchestrator mission PROJECT_ID --action reject --key MISSION_ID
```

نفّذ هذه الأمثلة على مهمة لا تزال awaiting_approval. يسمح النظام بمراجعة واحدة للخطة قبل الموافقة. الرفض نهائي لتلك المهمة. أنشئ أخرى عند تغيّر الهدف أو نسخة المشروع. إذا كنت تعمل من الويب، افتح Plan and checkpoints، عدّل JSON، ثم Save revised plan. الموافقة تشمل **الخطة المحفوظة**. بعد التشغيل اضغط Check progress أو Resume verification ثم Open evidence. لا يُعد ظهور review قرارًا بتطبيق الكود.

### حدود المهمة وإعادة التخطيط من الدليل

<!-- @image plan -->

اكتب هدفًا مثل «صفحة الدفع تتأخر». يقارن المدير الكلمات بأسماء الملفات والرموز، ويفحص العلاقات المباشرة ومؤشرات الأداء. راجع اللغات وعدد الروابط ونطاق Focus والملفات المحمية. يشرح قسم Plan and checkpoints أسباب المراحل في stage_reasons. تتوقف مرحلتا الإصلاح والاختبارات في خطة الأداء عند غياب الملاحظات. هذه خطة محلية تحددها قواعد، ولا تحتاج إلى نموذج لتخطيطها.

- **Active seconds** من 1 إلى 3600. القيمة الافتراضية 600. يُفحص الوقت عند حدود المراحل ويُستبعد وقت الانتظار في حالة paused. قد يكمل اختبار أو طلب بدأ قبل انتهاء الوقت.
- **Hosted request limit** من 0 إلى 9. الصفر يمنع طلبات التحليل الخارجية للمهمة. الحصة اليومية تُحتسب بالعمليات، وهذا الحد يعدّ الطلبات داخل العملية. لا يمثل مبلغًا بالدولار، ولا يمكنه رفع ميزانية الخادم. عندما تطلب التحليل المستضاف للمهمة يقصر المحرك اختيار نصوص المصدر على ملفات التركيز المقبولة. يظل ملخص الملاحظات وأسماء المسارات جزءًا من الطلب.
- **max_attempts** من 1 إلى 3 في JSON. تعديل الخطة لا يُشغّلها. راجع الفرق ثم وافق. يتشارك تعديل الخطة وإعادة التخطيط فرصة واحدة.
- **blocked** قد تعني أن الهدف يطلب إنشاء مشروع خارج إمكانات الوصفات. راجع السبب. اختر وصفة مدعومة أو قسّم الهدف إلى مراجعة محددة. لا يعني اكتمال المراجعة أن كل ما وصفته قد بُني.

للمثال التالي استخدم مشروعًا تجريبيًا فيه تعليق TODO. أنشئ مهمة توثيق محلية ثم وافق. إذا ظهرت ملاحظات في حالة review، اطلب replan. يبيّن delta المراحل التي ستضاف وينتظر النظام موافقة جديدة. الرفض هنا يلغي الخطة الجديدة ويحتفظ بأدلة التشغيل السابق.

```powershell
islam space orchestrator mission PROJECT_ID --action create --goal "documentation" --seconds 120 --calls 0
islam space orchestrator mission PROJECT_ID --action approve --key MISSION_ID
islam space orchestrator mission PROJECT_ID --action replan --key MISSION_ID
islam space orchestrator mission PROJECT_ID --action reject --key MISSION_ID
```

لرفض **التطبيق** بعد الموافقة على التنفيذ، افتح المهمة بعد تحديث الحالة واضغط Discard candidate. في التيرمينال استخدم الأمر التالي لمهمة حالتها review ولم تُطبّق. يمنع النظام تطبيق التشغيل لاحقًا. إن طبّقت التغيير من قبل، استخدم rollback بدلًا من discard.

```powershell
islam space orchestrator mission PROJECT_ID --action discard --key MISSION_ID
```

<!-- @image mission-cli -->

## مهمة ذكاء اصطناعي حقيقية • التخطيط والتنفيذ

هذه الطريقة مناسبة لإضافة دالة أو ميزة صغيرة يمكن حصرها في بضعة ملفات. الأمر plan العادي يحضّر خطة بالقواعد دون اتصال. اختر وصفة **autonomous** للحصول على تخطيط من الذكاء الاصطناعي. تحتاج إلى توكن معتمد وحصة وميزانية. **إنشاء الخطة يستهلك طلبًا مدفوعًا** حتى إذا رفضت تنفيذها لاحقًا.

### من التيرمينال

1. أنشئ مجلدًا باسم dispatch وفيه shipping.py فقط. ابدأ بهذا الكود التجريبي.

```python
def fee(quantity):
    return quantity * 4
```

2. سجّل الدخول واستورد المجلد. اقرأ معرّف المشروع من projects.

```powershell
islam space orchestrator login
islam space orchestrator usage
islam space orchestrator run --repo ./dispatch --workflow review
islam space orchestrator projects
```

3. اكتب هدفًا قابلًا للاختبار. أضف --full عند الإنشاء إذا أعددت Docker وصورة Python وتريد تنفيذ الاختبارات داخل المهمة. بدونه يفحص المحرك التركيب ويظل اختبار السلوك منفصلًا.

```powershell
islam space orchestrator mission PROJECT_ID --action create --recipe autonomous --model --calls 8 --goal "Add invoice_total(quantity, unit_cents) in shipping.py. Return quantity * unit_cents + fee(quantity). Reject negative arguments with ValueError. Preserve fee. Add only tests/test_shipping.py using unittest. Use agents review,repair,tests,judge."
```

4. اقرأ reason وcriteria وfocus وoutputs. انظر إلى planner.cost لمعرفة ما دُفع للتخطيط. لا يضمن هذا الرقم سعر المرحلة التالية. عند وجود مسار غير مرغوب استخدم reject وأعد صياغة المهمة. يُسمح بتعديل ترتيب المراحل المتوافقة مرة واحدة مع إبقاء الإصلاح والاختبارات والحكم. لا تضع أسرارًا في الهدف أو الملفات.

<!-- @image ai-plan -->

5. بعد الموافقة يستخدم النظام رقم عملية التخطيط نفسه. يرسل المقاطع المختارة، ينفّذ المراجعات المختارة، يقترح التطبيق والاختبارات ثم يعرض تقييمًا. راجع المخرجات قبل قبولها. لا تترك المهمة تعبر منتصف الليل UTC بين التخطيط والتنفيذ. إذا انتهى يوم العملية أنشئ مهمة جديدة بعد مراجعة الاستهلاك.

```powershell
islam space orchestrator mission PROJECT_ID --action approve --key MISSION_ID
islam space orchestrator mission PROJECT_ID --action resume --key MISSION_ID
islam space orchestrator status RUN_ID
islam space orchestrator patch RUN_ID
islam space orchestrator report --run-id RUN_ID --html -o dispatch.html
```

6. طبّق التغيير في النسخة المحلية فقط أو ارفضه. عند فشل التحقق اقرأ السجل وحدد السبب قبل تكرار أي طلب. انقطاع الاتصال قد يترك حجزًا مؤقتًا. لا يعيد resume الطلبات المدفوعة تلقائيًا.

```powershell
islam space orchestrator apply RUN_ID
islam space orchestrator rollback RUN_ID
```

### من الويب

شغّل الويب من نفس حساب نظام التشغيل بعد login. افتح المشروع ثم Missions. اختر autonomous وضع الهدف وفعّل Hosted analysis. حدّد عدد الطلبات من 5 إلى 9 بما يكفي للمراحل. اترك Pause مغلقًا. فعّل Docker tests فقط عندما يكون المحرك والصورة جاهزين. اضغط Plan only ثم وافق على إرسال طلب التخطيط. افحص الخطة والقائمة المصرّح بها، واضغط Approve saved plan للتنفيذ. استخدم Check progress ثم Open evidence لرؤية مراحل العمل وفروق الملفات. لا تتطلب قراءة الأدلة إعادة الدفع.

<!-- @image ai-result -->

<!-- @image ai-overview -->

### ماذا حدث في الاختبار الحي؟

استُخدم مشروع تعليمي مستقل. أرسل المخطط خطة ثم عملت المراجعة والتنفيذ وتوليد الاختبارات والحكم ضمن عملية واحدة. كانت تكلفة الطلبات الخمسة معًا 0.00061856 دولار. قارنا نص الدالة واختبرنا المخرجات في Docker بعد التنفيذ. نجحت الاختبارات الثلاثة التي ولّدها النظام واختبار قبول رابع مستقل يتحقق من أن إجمالي ثلاث قطع سعر كل منها 250 مع رسم 12 يساوي 762، وأن الكمية صفر تعطي صفرًا. هذه تكاليف تجربة محددة وقد تختلف للملفات والطلبات الأخرى.

<!-- @image ai-docker -->

## الكتابة المباشرة في مجلدك • ربط ومعاينة وتأكيد وتراجع

العمل العادي يجري على نسخة (snapshot) ولا يلمس ملفاتك أبدًا. هذه الميزة اختيارية، وتكتب نتيجة تشغيل مُتحقَّق منها في مجلدك الحقيقي عبر أربع خطوات منفصلة:

1. **الربط**: يقرأ المجلد ويحفظ بصمة (hash) لكل ملف ونوع نهايات الأسطر. لا يكتب شيئًا.
2. **المعاينة**: تعرض كل ملف سيتغير والفرق ونتائج الفحص على الملفات النهائية نفسها. لا تغيّر شيئًا على القرص، وتنتهي صلاحيتها بعد 10 دقائق.
3. **الكتابة**: بعد تأكيد ثانٍ تكتب فيه العبارة بالضبط، مثل `Write 2 files to My Shop`. يأخذ البرنامج نسخة احتياطية من كل ملف قبل أي تعديل.
4. **التراجع**: يعيد الملفات كما كانت بايتًا ببايت، ويحذف الملفات الجديدة فقط إذا لم تتغير.

```powershell
islam space orchestrator workspace link "D:\My Shop"
islam space orchestrator run --project PROJECT_ID
islam space orchestrator workspace preview RUN_ID
islam space orchestrator workspace apply RUN_ID --preview PREVIEW_ID
islam space orchestrator workspace history PROJECT_ID
islam space orchestrator workspace rollback TRANSACTION_ID --dry-run
islam space orchestrator workspace rollback TRANSACTION_ID --preview ROLLBACK_PREVIEW_ID
```

### أمر واحد لطلب تعديل جديد

```powershell
islam space orchestrator create "أضف دالة فاتورة مع اختبارات" --folder "D:\My Shop" --model
```

يسألك ثلاث مرات: هل ترسل طلب التخطيط المدفوع؟ هل توافق على الخطة؟ ثم اكتب عبارة التأكيد للكتابة على القرص. يحتاج الأمر توكن وميزانية، ومجلدًا فيه ملف مصدر واحد على الأقل. إذا لم يكن Docker مثبتًا وأضافت الخطة اختبارات، تُمنع الكتابة لأن الاختبارات لا يمكن تشغيلها، ويمكنك تصدير الرقعة بدلًا من ذلك.

### المكتبات الخارجية مثل Django

صندوق الاختبار الافتراضي لا يحتوي مكتبات. إذا كان في مشروعك `requirements.txt` فشغّل:

```powershell
islam space orchestrator workspace deps PROJECT_ID
islam space orchestrator workspace deps PROJECT_ID --build
```

يعرض الأمر الأول القائمة. أما الثاني فيطلب موافقتك، ثم يبني صندوق Docker خاصًا يحتوي تلك المكتبات فقط. لا يُثبَّت شيء على جهازك، ويُستخدم الإنترنت أثناء البناء فقط، ثم تعمل الاختبارات بلا إنترنت. تُرفض الأسطر التي تحتوي روابط أو مسارات أو خيارات مثل `-r`.

### من التيرمينال والويب

- **التيرمينال**: اضغط `8` (Disk). الزر الافتراضي هو Cancel، وزر الكتابة يحمل عبارة التأكيد نفسها.
- **الويب**: في «Proposed changes» يبقى زر «Apply to workspace» ضمن مجموعة «Snapshot only». أما «Preview changes on disk» فهو في مجموعة «Linked folder». قبل أول استخدام شغّل `islam space orchestrator workspace pair` وأدخل الرمز. الرمز يعمل مرة واحدة لمدة 15 دقيقة.
- **الربط من المتصفح غير ممكن**: يعرض المتصفح الأمر لتنفيذه في تيرمينال موثوق.

### ما الذي يُمنع؟

- **المجلدات**: جذر القرص، ومجلد المستخدم كاملًا، ومجلدات النظام، ومجلدات الشبكة، والروابط (junction وsymlink).
- **الملفات**: الإعدادات و`.github` و`.git` و`.env` و`setup.py`، وأي ملف ليس كود أو اختبار.
- **الكتابة فوق ملف جديد**: إذا ظهر ملف بالاسم نفسه بعد المعاينة.
- **الكتابة بعد تغيير**: إذا تغيّر أي ملف على القرص بعد المعاينة، أو أُضيفت قاعدة حماية في Memory.
- **ملفات المحرر غير المحفوظة**: لا يراها البرنامج، فاحفظها أو أغلقها قبل الكتابة.

### إذا انقطع الكهرباء أثناء الكتابة

تظهر الحالة «Recovery required». شغّل:

```powershell
islam space orchestrator workspace recover PROJECT_ID
```

يُرجع الأمر الملفات الأصلية. وإذا وجد ملفًا غيّره برنامج آخر يتركه كما هو ويخبرك به. بعد مراجعته استخدم `--resolve`.

لإيقاف الميزة بالكامل ضع المتغير `ISLAM_DISABLE_DISK_WRITES=1`. التفاصيل الكاملة في `docs/direct-workspace-editing.md`.

## الاختبارات وDocker • الفرق بين النجاح والتخطي

الفحص المحلي يراجع تركيب Python وJSON دون تشغيل التطبيق. إذا لم يُكتشف اختبار قابل للتنفيذ، لا تعتبر النتيجة إخفاقًا أو نجاحًا شاملًا. Docker أداة اختيارية لتشغيل الاختبارات في بيئة منفصلة بقيود موارد وشبكة. لا تشغّل مشاريع غير موثوقة على جهاز حساس.

```powershell
docker --version
docker info
docker image ls
```

افتح Docker Desktop على Windows وتأكد من عمل محرك حاويات Linux. اختر الصورة التي تحتاجها فقط. التحميل الأول يتطلب اتصالًا ومساحة تخزين. لا تسحب المنصة الصور تلقائيًا.

|النوع|التعرّف|تحميل الصورة|تخصيص صورة محلية|
|---|---|---|---|
|Python|ملفات test_ مع unittest أو pytest|`docker pull python:3.12-slim`|ISLAM_PYTHON_TEST_IMAGE|
|JavaScript|لاحقة .test.js أو .test.mjs|`docker pull node:22-slim`|ISLAM_NODE_TEST_IMAGE|
|C|Makefile يعرّف test|`docker pull gcc:14`|ISLAM_C_TEST_IMAGE|
|Java|ملف pom.xml|`docker pull maven:3-eclipse-temurin-21`|ISLAM_JAVA_TEST_IMAGE|

```powershell
islam space orchestrator run --repo ./shop --workflow review --full
islam space orchestrator run --repo ./shop --workflow tests --full --gate
```

عند احتياجك إلى pytest أو مكتبات خاصة جهّز صورة موثوقة تحويها قبل التشغيل. مثال تخصيص اسم صورة سبق أن بنيتها محليًا.

```powershell
$env:ISLAM_PYTHON_TEST_IMAGE = "my-tests:local"
islam space orchestrator run --repo ./shop --full
Remove-Item Env:ISLAM_PYTHON_TEST_IMAGE
```

المشغل يمنع الشبكة والسحب التلقائي ويشغّل نسخًا مؤقتة بقيد CPU واحد وذاكرة 512 ميغابايت ومهلة تقارب 90 ثانية لكل فحص. يتطلب Maven اعتمادات مسبقة لأنه يعمل دون اتصال. لا يوجد مشغّل TypeScript مستقل تلقائي هنا.

|الحالة|كيف تتصرف؟|
|---|---|
|passed|انظر ما الذي نُفّذ فعلًا. نجاح فحص التركيب لا يثبت صحة الحسابات.|
|failed|اقرأ رسالة الفشل وقارن Before وAfter. قد يكون الاختبار فشل قبل التعديل أيضًا.|
|blocked|تأكد من تشغيل Docker والصورة والصلاحيات والمهلة.|
|skipped|الفحص لم يُطلب أو لم يعثر البرنامج على مشغّل مدعوم.|
|cancelled|توقف التشغيل عند حد مرحلة. تحقق من آخر حدث قبل البدء مجددًا.|
|needs_review|نتيجة تستدعي مراجعة فشل أو عائق. لا تُطبّق تلقائيًا.|
|paused|المقترح محفوظ وينتظر متابعة مهمة محلية.|

### تشغيل لوحة البرنامج داخل Docker Compose

من جذر المصدر يمكن بناء خدمة مستقلة ذات volume منفصل. هذا يختلف عن تشغيل اختبارات المشاريع عبر Docker. لا يُركّب مقبس Docker المضيف داخل الحاوية. استخدم Files أو ZIP أو Git أو Write code. تحتاج المسارات المحلية للمضيف وخدمة AI واختبارات Docker المتداخلة والموافقة على المهمات إلى تشغيل سطح المكتب.

```powershell
docker compose config -q
docker compose up -d --build
docker compose ps
docker compose logs
docker compose down
```

المنفذ 9000 محلي. أوقف خدمة أخرى تستعمله أولًا. لا تستخدم خيار حذف volumes إن كنت تحتاج البيانات. لم يكن Docker متاحًا لاختبار هذه النسخة محليًا.

### كيف تتأكد من أن العزل يعمل؟

في بيئة Ubuntu المخصصة للاختبار استخدمنا Docker Engine 29.1.3 مع صورة python:3.12-slim. تعطّل أول تشغيل بسبب عدم قدرة المستخدم 65534 على قراءة المجلد. أصبح مجلد الاختبار داخل مجلد خارجي خاص، وترتبط النسخة الداخلية بالحاوية للقراءة فقط. لا تحتاج لتغيير صلاحيات مشروعك. أُوقف محرك التجربة بعد الانتهاء. لإعادة التجربة تحتاج محرك Docker يعمل في نفس بيئة البرنامج.

من جذر حزمة المصدر بعد تثبيت البرنامج شغّل المثال التالي على نظام مزوّد بـ Docker. يُنزّل الأمر الثاني صورة الاختبار عند الحاجة. ينفّذ السكربت مثالًا محليًا مستقلًا ويكتب الأدلة في docker.json داخل مجلد العمل.

```bash
docker version
docker pull python:3.12-slim
python tools/verify_notifications.py
```

ظهور FAILED في بداية الصورة مقصود. أعطى الاختبار دالة دفع خاطئة فعادت 0 بدل 9. في المهمة المنفصلة التالية كان الدفع سليمًا. توقّفت المهمة بعد إعداد الاقتراح ثم استُعيدت من SQLite. نجح اختبار الدفع الأساسي، ثم اختباران مع الإشعارات، ثم ثلاثة مع اختبار قبول إضافي يتحقق من ترتيب الإشعارات وعزل مستخدم ثالث. تحقّق السكربت من بقاء نص الدفع مطابقًا ومن استعادة كامل النسخة بعد rollback.

<!-- @image docker -->

## التقارير وشرط الجودة وCI

```powershell
islam space orchestrator history -n 20
islam space orchestrator status RUN_ID
islam space orchestrator gate --run-id RUN_ID --min-score 85
islam space orchestrator report --run-id RUN_ID --html --output review.html
islam space orchestrator patch RUN_ID --output proposed.patch
```

يقبل status وpatch معرّفًا موضعيًا ويمكن اختصاره إذا كان فريدًا. تقرير report وشرط gate يأخذان `--run-id`. عند حذف المعرّف يختار البرنامج أحدث تشغيل متاح. استخدم اسم ملف جديدًا كي لا يصطدم بتصدير موجود. التقارير قد تتضمن اقتراحات كود وسياقًا حساسًا، فراجعها قبل المشاركة.

افتح الملف في المتصفح، وقارن درجة قبل وبعد وأقسام الجودة والأداء والبنية والملاحظات الدفاعية. راجع خط الزمن والفحوصات والفروق. للطباعة استخدم Print أو Ctrl+P ثم Save as PDF. عيّن اتجاه الطباعة المناسب وراجع المعاينة. قد يختلف تقرير سجل قديم إذا لم يحتوِ بيانات الجودة.

### كيف تُحسب الدرجة؟

تبدأ من 100. تخصم 20 لكل ملاحظة عالية و7 للمتوسطة و2 للمنخفضة و15 لكل فحص فاشل، بحد أدنى صفر. الحد الافتراضي 80. حتى مع 98 قد يُظهر Gate حالة HOLD إذا لم يكتمل التشغيل أو لم ينجح فحص واحد على الأقل أو بقيت ملاحظة عالية أو فحص فاشل أو محجوب أو لم تنجح الحزمة المعزولة المطلوبة. غيّر العتبة لتقييم واحد دون تغيير القواعد الدائمة.

```powershell
islam space orchestrator run -r ./src --workflow review --gate --min-score 85 --json > result.json
$LASTEXITCODE
```

رمز 0 نجاح الأمر. يعيد gate حالة 2 عند HOLD. قد يعني 2 أيضًا خطأ في صيغة CLI، فاقرأ الرسالة والـJSON. التشغيل غير المكتمل دون gate قد يعيد 1. يعيد Ctrl+C عادة 130. لا تنشر result.json علنًا لأنه قد يحوي بيانات المشروع. في CI استخدم مجلدًا مؤقتًا وبيئة اعتماد خالية ولا تضف --model دون إعداد مخوّل. تقييم النسخة المقترحة لا يعني أن ملفات مستودعك تغيّرت.


## المشغّل • إدارة المستخدمين والميزانية

**هذه الأوامر تخص صاحب الخدمة.** رؤية صيغة الأمر في GitHub لا تمنح صلاحية. يستخدم برنامج الإدارة اعتمادًا خاصًا في مخزن نظام التشغيل ثم يتحقق الخادم من الصلاحية. تشغيل login بمفتاح شخص عادي لا يجعله أدمن. لا توجد كلمة سر مشتركة ضمن الحزمة. إذا انتقلت إلى حاسوب جديد تحتاج إلى تجهيز اعتماد المشغّل من مالك الخدمة. لا تنسخ بيانات مخزن الاعتماد أو تشارك نافذة الإدارة.

### جولة عملية بحساب أحمد

اختر اسمًا جديدًا من 2 إلى 31 حرفًا. يبدأ بحرف إنجليزي صغير ثم حروف صغيرة أو أرقام أو _ أو -. أوامر هذا الفصل تغير خدمة حقيقية إذا كان لديك اعتماد أدمن. لا تلصق كل الأمثلة دفعة واحدة. الأسماء والقيم أمثلة تعليمية.

```powershell
islam admin
islam admin users
islam admin online
islam admin --watch
```

تعرض المراقبة تحديثًا كل عشر ثوان تقريبًا. الخروج بـ Ctrl+C. يشير online إلى نشاط في آخر 120 ثانية تقريبًا. تُرسل الجلسة التفاعلية نبضة دورية عند توفر اعتماد المستخدم. غياب النشاط لا يثبت أن الحاسوب مطفأ. هذا لا يعرض شاشة المستخدم أو ملفاته.

### الطريقة أ • إنشاء مباشر

```powershell
islam admin create-user ahmed --limit 20 --budget 0.02
```

يعرض التيرمينال في نافذتك الخاصة توكن استخدام واحدًا. انسخه مرة واحدة وأرسله للاسم الصحيح بقناة خاصة. لا ترسل اعتماد الأدمن. يثبت أحمد الحزمة، ثم يشغّل login ويلصق الرمز عند الطلب ويستطيع البدء. اختبر معه usage. لا تحتاج إلى approve بعد create-user.

### الطريقة ب • دعوة تنتظر الموافقة

```powershell
islam admin invite sara --budget 0.02
islam admin pending
islam admin approve sara --limit 20
```

يظهر التوكن بعد invite. إذا حاولت سارة الدخول قبل الموافقة تظهر pending_approval. بعد الموافقة تستخدم الرمز نفسه. لا تصدر توكنًا جديدًا لمجرد الانتظار. اختر إحدى الطريقتين لكل حساب. لا تستخدم اسمًا سبق إنشاؤه لاختبار طريقة أخرى.

### الحصص والأموال

```powershell
islam admin usage ahmed
islam admin limit ahmed 30
islam admin budget ahmed 0.03
islam admin global-budget 0.05
islam admin logs
```

|العنصر|القيمة ومعناها|
|---|---|
|limit|عدد تشغيلات الخدمة المستضافة في يوم UTC. الافتراضي 3 للحساب الجديد. النطاق من 0 إلى 1000.|
|budget|سقف مالي يومي للحساب بالدولار، الافتراضي 0.02. النطاق من 0 إلى 100.|
|global-budget|السقف اليومي المشترك للخدمة. خفضه يؤثر في الجميع، ولا يعيد ما صُرف.|
|USD incl. holds|المبالغ المصروفة مع الحجوزات المعلقة. قد يُرفض طلب إذا لم تكفِ الكمية المتبقية لحجز مرحلته التالية.|
|RUNS|عدد المهمات المستضافة المختلفة. قد تستهلك مراحل متعددة من العملية نفسها مالًا إضافيًا دون احتساب مهمة جديدة.|
|LAST UTC|آخر نشاط مسجل بتوقيت UTC. التجدد عند 00:00 UTC.|

إعطاء أحمد 20 عملية ثم رفع الحد إلى 30 إذا استهلك 5 يجعله عند 5/30 ويبقى 25، بشرط كفاية المال. لا تجمع الأرقام على أنها وعد بإكمال هذا العدد. الصفر يوقف الاستخدام ولا يعني غير محدود. ترك أحد الخيارين في create-user يستخدم الافتراضي. في حساب موجود لا يغير أمر limit الميزانية والعكس صحيح. التحليل المحلي غير المدفوع يظل مستقلًا.

### الحظر وفقدان التوكن والإيقاف العام

|الإجراء|النتيجة|
|---|---|
|`islam admin ban ahmed`|حظر الاستخدام المستضاف مؤقتًا.|
|`islam admin unban ahmed`|رفع الحظر. لا يعيد توكنًا سبق إبطاله.|
|`islam admin rotate ahmed`|إصدار رمز بديل وإبطال القديم. أعطه لصاحبه كي يعيد login. لا تُصفَّر الحصة.|
|`islam admin revoke ahmed`|إبطال الرمز الحالي. لا يعني مسح كود المستخدم من حاسوبه.|
|`islam admin shutdown`|إيقاف قبول طلبات AI الجديدة لجميع المستخدمين. لا يلغي طلبًا أرسل سابقًا.|
|`islam admin resume`|إعادة السماح للطلبات مع بقاء حدود المستخدم والخدمة.|

عند الاشتباه بتسريب توكن مستخدم، احظره مؤقتًا وراجع السجل ودوّر التوكن وشاركه خصوصيًا ثم ألغ الحظر عند الحاجة. إذا كان الاعتماد المفقود اعتماد المشغّل نفسه، لا تتعامل معه كتوكن مستخدم. يتولى المالك إعادة تهيئته عبر القناة الخاصة بالخادم.

## لوحة الأدمن في المتصفح

```powershell
islam admin web --port 9041
```

1. افتح نافذة PowerShell خاصة. يتحقق الأمر أولًا من صلاحيات الإدارة.
2. افتح `http://127.0.0.1:9041` على نفس الجهاز. أدخل **رمز الاقتران المؤقت** المعروض في التيرمينال واضغط Unlock. لا تضعه في عنوان الصفحة. لا تستخدم توكن المستخدم هنا.
3. راقب حالة AI والإنفاق من السقف العام. اضغط Account أو Runs لترتيب الصفوف وRefresh للتحديث. يحدث تحديث دوري كل 30 ثانية أثناء فتح اللوحة.
4. عند وجود دعوة اضغط approve وأدخل 20، ثم أكّد الاسم والقيمة. لتعديلها اضغط limit وأدخل 30. يمكن تعديل الميزانية والحظر وفكه والإبطال من صف الحساب. ألغِ التأكيد إذا لم تكن متأكدًا. لا تعاود تنفيذ أمر مالي قبل التحقق من النتيجة.
5. يغيّر Daily ceiling الميزانية العامة. Pause requests وResume requests يؤثران على الخدمة كلها. قسم Activity يوضح آخر العمليات.
6. اختر Lock لإنهاء الاقتران، ثم Ctrl+C لإيقاف الخادم. صلاحية جلسة الإدارة المحلية 15 دقيقة من إطلاق الخادم. يلزم إعادة التشغيل للحصول على رمز جديد. هذه المهلة مختلفة عن صلاحية توكن المستخدم.

تبقى إجراءات إصدار الأسرار create-user وinvite وrotate داخل التيرمينال الخاص. تعرض الصور التالية لوحة حقيقية موصولة **بقاعدة حسابات محلية مستقلة**. سجّل حساب buyer خمس مراجعات مكتملة قبل رفع حصته. لا تمثل حسابات إنتاج ولا تغيّر ميزانيتك.

<!-- @image admin-pending -->

<!-- @image admin-approved -->

<!-- @image admin-limit -->

### إدارة Supabase الحية

تعمل لوحة islam admin web مع حسابات Supabase الحقيقية. تأكد أن العنوان يشير إلى HOSTED AI. استخدم Filter account واكتب الاسم الكامل لحصر العرض بحساب واحد. يظهر في بطاقة Policy استهلاك الشهر والإجمالي وعدد الأجهزة والحجوزات والصلاحية. تبقى إدارة local_control في الفصل التالي مستقلة.

```powershell
islam admin policy buyer monthly --value 30
islam admin policy buyer lifetime --value 100
islam admin policy buyer expiry --value 2030-01-01T00:00:00Z
islam admin policy buyer devices --value 2
islam admin policy buyer end-session --value SESSION_LABEL
islam admin policy buyer disconnect
islam admin policy buyer monthly --value unlimited
islam admin policy buyer lifetime --value unlimited
islam admin policy buyer expiry --value never
```

استبدل buyer بحسابك التجريبي. لا تنفّذ كل الأسطر بلا مراجعة. كل أمر يغيّر خاصية واحدة. استخدم SESSION_LABEL الظاهر بجانب End. يُغلق disconnect جميع الجلسات المسجلة لهذا المستخدم. لا يغيّر التوكن. لمنع عودة المستخدم اختر ban أو revoke. تغيير devices أو expiry يفصل الجلسات أيضًا. القيمة صفر توقف القبول للحد المعني. لا تعني unlimited إزالة السقف اليومي أو الميزانية.

عند أول login على الإصدار الجديد يُسجل معرّف عشوائي للمساحة المحلية ولا تُقرأ مواصفات العتاد. الحد الافتراضي للحسابات الجديدة جهاز واحد. علامة legacy تعني أن الحساب السابق لم ينتقل بعد إلى الجلسات المسجلة. اطلب تسجيل الدخول من النسخة الجديدة أو حدّد devices بنفسك. احرص على استخدام نفس مجلد البيانات لتجنب احتساب تثبيت ثانٍ. لا تخلط بين online خلال آخر دقيقتين وبين وجود جلسة مسجلة.

في الصور التالية استخدمنا حسابًا مؤقتًا فعليًا. قبلت البوابة خمس عمليات بعشرة طلبات إجمالًا. انتقل الاستخدام من 5/20 إلى 5/30. أُغلق الجهاز ثم رفضت البوابة الطلب التالي حتى تسجيل الدخول. تحققنا من انتهاء الصلاحية ورفض التوكن السابق بعد التدوير. أُبطل الحساب بعد الاختبار. تكلفة العمليات الخمس 0.00069374 دولار دون حجوزات معلقة.

<!-- @image hosted-20 -->

<!-- @image hosted-30 -->

<!-- @image hosted-disconnect -->

## إدارة حسابات محلية مع حدود الجلسات

هذا الفصل يخص وحدة مستقلة تعمل على جهاز المشغّل. تتيح تجربة سياسات الحسابات والحصص على مراجعات حقيقية دون اتصال بخدمة مدفوعة. استخدمها من حساب نظام تشغيل موثوق. من يستطيع تغيير قاعدة SQLite مباشرة يستطيع تغيير بياناتها. لا تمنح أشخاصًا آخرين وصولًا إلى جهازك من أجل استخدامها. لا تتحكم هذه الوحدة في أمر run المحلي العادي أو حسابات الخدمة المستضافة.

### ابدأ بصفتك المدير

افتح نافذة خاصة، فعّل بيئة الإصدار المرفق، واستخدم المجلد نفسه لقيمة ISLAM_ORCHESTRATOR_HOME في كل النوافذ. لا تضع المفاتيح ضمن الأمر نفسه. تُدخلها عندما يطلب البرنامج ذلك. لا تُظهر شاشة الإصدار في بث أو لقطة.

```powershell
python -m islam_space_orchestrator.local_control init
python -m islam_space_orchestrator.local_control invite buyer
python -m islam_space_orchestrator.local_control web
```

1. يُهيّئ init قاعدة local-access/control.sqlite3 مرة واحدة ويعرض مفتاح المشغّل. احفظه في مدير كلمات المرور. عند وجود قاعدة مهيأة يتوقف دون تغيير صاحبها.
2. يطلب invite مفتاح المشغّل ويُصدر توكنًا لمستخدم معلّق. جرّب open في نافذة ثانية قبل قبول الدعوة، وسترى رفضًا. أمر create يتجاوز انتظار الدعوة ويُنشئ حسابًا نشطًا بحد افتراضي 3 عمليات يوميًا.
3. يطلب web مفتاح المشغّل، ثم يعطي رمز اقتران محليًا مؤقتًا. استخدم العنوان الذي يطبعه، وافتح اللوحة وتأكد من ظهور LOCAL ACCESS. لا تشغّل لوحتين على المنفذ نفسه. اضغط approve وأدخل 20.
4. استخدم refresh بعد تشغيل خمس مراجعات. اضغط limit وأدخل 30. يجب أن يتغير المقام وحده. تبقى النتيجة 5 من 30 حتى لو خرج المستخدم وعاد في اليوم نفسه.

### نفّذ المراجعات باسم المستخدم في نافذة ثانية

استخدم توكن المستخدم المحلي في كل مطالبة. شغّل من مجلد التسليم الذي يحتوي على examples. يكفي open مرة واحدة على الجهاز نفسه ما دامت الجلسة مسجلة. كرر الأمر run خمس مرات لاختبار المثال.

```powershell
python -m islam_space_orchestrator.local_control open
python -m islam_space_orchestrator.local_control run ./examples/shop
python -m islam_space_orchestrator.local_control usage
python -m islam_space_orchestrator.local_control logout
```

كل تشغيل محلي عبر هذه الوحدة يحجز عملية ثم يراجع المشروع ويسجل النتيجة تحت local-access/runs. لا تُخصم أموال مقابل هذه المراجعات. يظهر عدد الحجوزات المفتوحة باسم Holds. عند التعطل راجع السجل قبل إعادة المحاولة لأن الحجز السابق يمكن أن يبقى محسوبًا. تستخدم الجلسات معرّفًا عشوائيًا محفوظًا في ملف device، دون قراءة معلومات العتاد. تعني online هنا وجود جلسة مسجلة حتى الخروج أو الفصل.

|التحكم|مثال|النتيجة|
|---|---|---|
|monthly|30|تتوقف العملية الحادية والثلاثون في شهر UTC نفسه|
|lifetime|80|سقف إجمالي منذ إنشاء الحساب|
|expiry|2030-01-01T00:00:00Z|تنتهي الصلاحية عند اللحظة المحددة. استخدم never لإزالة المهلة|
|devices|2|يُغلق الجلسات الحالية ويتيح تسجيل جهازين. الصفر يمنع التسجيل|
|End ورقم الجلسة|اختر معرّفًا واحدًا|تنقطع الجلسة المختارة وتبقى الأخرى|
|disconnect|كل الأجهزة|تُحذف جميع الجلسات. يظل الدخول بتوكن صالح ممكنًا|
|ban ثم unban|تعليق مؤقت|يلزم فتح جلسة من جديد بعد رفع الحظر|
|revoke|إبطال|يمنع استعمال الحساب المبطَل|
|Pause requests|إيقاف مؤقت|يرفض حجوزات جديدة على هذه القاعدة|

القيمة 0 في حدود العمليات تمنع التشغيل. كلمة unlimited متاحة فقط للسقف الشهري والإجمالي. يبدأ الحساب دون سقف إضافي لهذين البندين مع بقاء الحد اليومي. يبدأ العد اليومي عند منتصف الليل UTC. عند تغيير expiry أو devices أعد فتح الجلسة. لا تُعامل تجربة الميزانية المحلية كإيصال دفع من الخدمة المستضافة.

```powershell
python -m islam_space_orchestrator.local_control create seconduser
python -m islam_space_orchestrator.local_control rotate buyer
```

يصدر rotate توكنًا جديدًا للمستخدم نفسه، ويغلق جلساته ويُبقي الاستخدام. لا يقبل التوكن القديم. اختبرنا هذا الرفض، وقطع جلسة منفردة، وانتهاء الصلاحية، وطلبين متزامنين يتجاوز مجموعهما ميزانية الاختبار. استخدمت اختبارات الزمن ساعة مضبوطة واختبارات المبالغ حجوزات محلية.

<!-- @image session -->

## الخدمة المحلية في الخلفية

### متى أستخدمها؟

لواجهة تبقى مفتوحة بعد إغلاق نافذة التشغيل العادية. هذه الخدمة تعمل لكل مجلد بيانات محلي، ولا تسجل نفسها تلقائيًا للبدء مع Windows. شغّلها بحساب النظام الذي تستخدمه ولا تعرضها على شبكة عامة.

```powershell
islam server start --port 9000
islam server status
islam server logs --lines 50
```

افتح `http://127.0.0.1:9000`. تحقق أن status يذكر العنوان الذي تفتحه. ينشئ البرنامج بيانات تشغيل وسجلًا داخل مجلد الحساب. إذا وجدت خادمًا آخر مسجلًا فلن يؤدي تمرير منفذ جديد بالضرورة إلى نقله. أوقفه ثم ابدأ بالمنفذ المطلوب.

```powershell
islam server restart
islam server stop
```

أمر restart يعيد استخدام المنفذ المسجل، بينما يوقف stop الخادم المحلي. هذان الأمران لا يوقفان خدمة AI لباقي مستخدمي النظام. استخدم `islam admin shutdown` فقط عند الحاجة الإدارية العامة. إذا استخدمت --web مباشرة، فأوقف نافذة التشغيل نفسها بـ Ctrl+C.

## VS Code • التثبيت والمقارنة

بعد تثبيت ملف wheel في البيئة، افتح VS Code وتحقق من أن المجلد محلي وتثق بمصدره. لا تعطل حماية Workspace Trust لأجل تشغيل الإضافة. في Extensions افتح قائمة النقاط ثم Install from VSIX واختر `islam-space-studio-0.3.0.vsix` المرفق. البديل من PowerShell داخل مجلد التسليم هو الأمر التالي.

```powershell
code --install-extension .\islam-space-studio-0.3.0.vsix
(Get-Command islam.exe).Source
```

انسخ المسار الكامل إلى إعداد المستخدم `islamSpace.executable`، خصوصًا عند تعدد بيئات Python. استخدم الملف التنفيذي islam.exe وليس ملف cmd قديمًا. أعد تحميل نافذة المحرر بعد تغيير التثبيت إن لزم. افتح Command Palette بواسطة Ctrl+Shift+P وابحث عن Islam Space.

|الأمر|السلوك|
|---|---|
|Analyze Selection|حدد نصًا في المحرر أولًا. تُرسل القطعة المحددة إلى CLI محلي فقط، وقد يظهر خطأ تركيب إذا كانت القطعة ناقصة السياق.|
|Analyze File|يقرأ محتوى المستند الحالي بما فيه التعديل غير المحفوظ. يعرض الملاحظات في Problems ويحتفظ بالمقترح الأول.|
|Analyze Workspace|يحلل المجلد المحلي المرتبط بالملف النشط. احفظ الملفات أولًا. للمشروعات المتعددة اختَر الملف من الجذر المطلوب.|
|Generate Tests|يقترح فحصًا محليًا عند دعم الملف. الملفات الجديدة تظهر للمعاينة، وانقلها يدويًا بعد مراجعتها.|
|Show Diff|يفتح مقارنة للمقترح الأول من التحليل الأخير. إذا لم توجد تغييرات لا يُنشئ فرقًا وهميًا.|
|Accept Change|يتطلب عرض الفرق أولًا وموافقة منفصلة ومنع تغير إصدار المستند. يغيّر المحرر دون الحفظ على القرص. Ctrl+Z للتراجع قبل الحفظ.|
|Open Dashboard|يشغل واجهة الويب المحلية من CLI. لا يرسل المشروع إلى AI تلقائيًا.|
|Cancel|يطلب إنهاء عملية التحليل التي بدأتها الإضافة. لا يوقف خادم الأدمن.|

افتح Output ثم قناة Islam Space لعرض ملخص التشغيل. إذا ظهرت رسالة Document changed فشغّل التحليل مجددًا ولا تفرض نتيجة قديمة. الإضافة محلية وملف VSIX غير منشور في المتجر. لا يدخل توكن الأدمن ضمن إعداداتها.

### إثبات التشغيل من المحرر

الصورة من نافذة Extension Development Host بملف تجريبي اسمه يحتوي حروفًا عربية ومسافة. اختبرنا عرض المقارنة ورفض الموافقة بعدما تغير الملف، وتوليد الاختبارات وتحليل المجلد وإلغاء التشغيل. لا تعطل Workspace Trust في حساب العمل. استخدمت التجربة ملف تعريف معزولًا ومجلدًا أنشأناه خصيصًا.

<!-- @image vscode -->

## استكشاف الأعطال • ماذا أفعل إذا ظهرت رسالة؟

|العرض|التشخيص والخطوة التالية|
|---|---|
|islam غير معروف|تحقق من تفعيل البيئة والمسار ثم جرّب exe مباشرة. قارن `python -m pip show islam-space-orchestrator` مع `Get-Command islam -All`.|
|No such option: --all|غالبًا تستخدم إصدارًا قديمًا. ثبّت ملف 0.3 محليًا وتحقق من run --help.|
|Admin credential unavailable|الاعتماد الإداري غير متاح لحساب نظام التشغيل الحالي. لا يمنح تثبيت الحزمة صلاحية.|
|admin_required|العملية محصورة بالمشغّل. اسم الحساب لا يمنح الامتياز.|
|pending_approval|تحتاج موافقة المشغّل ثم إعادة تسجيل الدخول بالتوكن نفسه.|
|access_denied|تحقق من الحظر أو الإبطال أو تدوير التوكن. لا ترسل التوكن في رسالة تشخيص.|
|daily_limit|انتهت الحصة العددية. انتظر تجدد UTC أو اطلب تعديلها.|
|budget_limit|قد تنفد ميزانية الحساب أو السقف العام أو لا يكفي المتبقي لحجز المرحلة. افحص usage وسجل الإدارة.|
|Gateway unavailable أو timeout|تحقق من الإنترنت والحالة. لا تعاود طلبًا مدفوعًا مجهول النتيجة قبل مراجعة usage.|
|Account changed|أغلق النافذة القديمة وشغّل جلسة من الحساب الحالي.|
|Protected path|راجع قواعد Memory. لا تنسَ القاعدة إلا إن كنت تقصد السماح فعليًا.|
|Conflict أو Snapshot changed|تغير الإصدار بعد التحليل. افتح المراجعة الأخيرة وأعد التحليل أو أنشئ مهمة جديدة.|
|Missing dependency or cycle|راجع Depends on وتأكد أن كل معرّف موجود وأن المسار لا يعود لنفسه.|
|No proposed changes|قد تكون مراجعة فقط أو لا يوجد تصحيح قابل للتطبيق. راجع الملاحظات قبل طلب patch.|
|blocked أو Docker unavailable|تحقق من docker info ومن وجود الصورة المناسبة واعتمادياتها. استخدم التحليل المحلي دون --full مؤقتًا.|
|Port already in use|اعرض server status وتأكد من النافذة التي تستخدم المنفذ أو اختر منفذًا آخر. لا توقف عمليات لا تعرفها.|
|لا أرى مشاريعي|تحقق من هوية الحساب ومجلد البيانات ونسخة التشغيل ومنفذ المتصفح. لا تحذف قاعدة البيانات.|
|تعذر حفظ التقرير|تحقق من صلاحية كتابة المجلد ومن أن اسم الملف جديد.|
|خطأ في مخزن الاعتماد|استعمل جلسة مستخدم محلية فيها خدمة مخزن اعتماد فعالة، أو اكتفِ بالتحليل المحلي.|

### قائمة مراجعة قبل مشاركة تقرير

تأكد من صلاحية مشاركة الكود، واحذف من النسخة التي ستشاركها أي معلومات حساسة، وبيّن ما إذا نُفذت اختبارات المشروع بالفعل، وحدّد المراجعة التي يعرضها التقرير. أبقِ مجلد SQLite وسجلات الخدمة وبيانات اعتماد المستخدم والأدمن خارج المشاركة.

## التشغيل البرمجي • المحرر والملفات والسجل

أمر editor مخصص لربط المحررات. يتلقى وثيقة JSON واحدة على stdin بترميز UTF-8 وإصدار 1. القيم المقبولة هنا review وrepair وtests فقط. لا يستخدم هذا الجسر خدمة مدفوعة. يضيف نسخة إلى مساحة العمل، ويعيد كائنًا فيه version وrun. في PowerShell حديث يمكن تجربة المثال التالي.

```powershell
'{"version":1,"workflow":"review","files":{"demo.py":"value = 1"}}' | islam space orchestrator editor
```

للتكامل مع أداة بناء، يفضَّل `run --json`. اقرأ status وnodes وevents وchecks.before وchecks.after وquality وchanges. يشير seq إلى ترتيب التسجيل، ولا يثبت أن المراحل المستقلة نُفذت تسلسليًا. قد يكون job_id موجودًا عند التشغيل المستضاف. لا تسجل محتوى changes أو الكود المختار في سجل عام. عند حفظ ملف الخطة اترك أسماء المراحل ثابتة، ولا تخلط ملف run كاملًا مع ملف Pipeline.

### تدريب عملي للتحقق من منطق المتجر

المجلد examples/shop في حزمة المصدر يحتوي خصمًا مطبقًا مرتين عن قصد. حساب 100 مع خصم 10 بالمئة يعطي 81 بدل 90. قد تنجح فحوصات التركيب رغم وجود هذا العيب. في نسخة تجريبية من المثال فقط، افتح price.py وبدّل التعبير `price * factor * factor` إلى `price * factor`، ثم قارن اختبار السعر قبل وبعد. لا تنفذ اختبارات مستودع مجهول على جهازك. الأمر التالي مخصص للمثال التعليمي الذي راجعت مصدره.

```powershell
cd examples/shop
python -m unittest discover -s tests -v
```

توقع فشل الاختبار في المثال الأصلي ونجاحه بعد التصحيح. هذا تمرين يوضح الفرق بين نجاح التحليل وصحة السلوك، ولا يفترض أن الإصلاح الآلي المحلي يستطيع إصلاح منطق الخصومات.
