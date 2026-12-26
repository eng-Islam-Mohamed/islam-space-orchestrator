---
title: الأوامر
description: كل أوامر Islam Space Orchestrator وخياراتها.
tableOfContents:
  maxHeadingLevel: 3
---

يبدأ كل أمر بـ `islam`. وكل الأوامر، ما عدا القصيرة، جزء من `islam space orchestrator`. أضف `--help` إلى أي أمر لتقرأ المعلومات نفسها في الطرفية، بالإنجليزية.

الكلمات المكتوبة بأحرف كبيرة، مثل `PROJECT_ID`، تضع مكانها قيمك أنت. يعرض `projects` معرّفات المشاريع، ويعرض `history` معرّفات التحليلات.

## الأوامر القصيرة

تكفي هذه الأوامر معظم الناس.

### islam start

يفتح البرنامج، مثل islam space orchestrator تمامًا.

```text
islam start [FOLDER] [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `FOLDER` | المشروع الذي تريد فتحه: مجلد أو ملف أو ZIP أو رابط Git يبدأ بـ HTTPS. |
| `--web` | يفتح البرنامج في المتصفح بدل هذه النافذة. |
| `--no-motion` | يتخطى المقدمة والحركات في الطرفية. |

```sh
islam start
islam start ./my-project
islam start --web
```

### islam status

يعرض حسابك، وهل يستطيع استخدام الذكاء الاصطناعي الآن، وهل تعمل لوحة المتصفح في الخلفية، وهل يوجد إصدار أحدث.

```text
islam status
```

### islam login

يسجّل دخولك لاستخدام الذكاء الاصطناعي. يطلب الرمز الذي أُعطي لك، ويحفظه في مخزن كلمات المرور في هذا الحاسوب.

```text
islam login
```

### islam logout

يسجّل خروجك من هذا الحاسوب. ويبقى الحساب ومشاريعه.

```text
islam logout
```

### islam stop

يوقف لوحة المتصفح التي تعمل في الخلفية، إن وُجدت.

```text
islam stop
```

### islam intro

يعرض مشهد البداية من جديد. اضغط Enter لإغلاقه.

```text
islam intro
```

### islam

يجد Islam Space المشكلات في كودك ويصلحها. اكتب islam start لفتحه.

```text
islam [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `--version` | يعرض الإصدار المثبت. |

## فتح البرنامج

### islam space orchestrator

يفتح البرنامج، أو يشغّل أمرًا واحدًا على مشروع.

```text
islam space orchestrator [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `--web` | يفتح اللوحة في المتصفح بدل الطرفية. |
| `--no-browser` | مع `--web`، يعرض عنوان اللوحة دون فتح المتصفح. |
| `--port` | منفذ اللوحة على هذا الحاسوب، أو 0 لاختيار منفذ تلقائيًا. الافتراضي: `0`. |
| `--import` | يفتح عند البدء هذا المجلد أو الملف أو ملف ZIP أو رابط Git عبر HTTPS. |
| `--text-art` | يستخدم نصًا بدل الصور في الطرفية. |
| `--result` | يفتح تحليلًا محفوظًا بمعرّفه، في الطرفية أو في المتصفح. |
| `--no-motion` | يتخطى المقدمة والحركات في الطرفية. |

```sh
islam space orchestrator
islam space orchestrator --web
islam space orchestrator --import ./my-project
```

## الفحص والإصلاح

### run

يشغّل تحليلًا من سطر الأوامر.

```text
islam space orchestrator run [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `--repo`, `-r` | مجلد محلي أو ملف كود أو ملف ZIP أو رابط Git عبر HTTPS. |
| `--project` | معرّف مشروع مفتوح من قبل. |
| `--ref` | الفرع أو الوسم (tag) لرابط Git عبر HTTPS. |
| `--workflow` | ما يجب فعله: `repair` أو `review` أو `security` أو `performance` أو `tests` أو `architecture`. الافتراضي: `repair`. |
| `--all` | يشغّل كل الوكلاء. هذا هو الإصلاح الكامل. وما زال الذكاء الاصطناعي يحتاج إلى `--model`. |
| `--agents` | هؤلاء الوكلاء فقط، تفصل بينهم فواصل إنجليزية: `review` و`security` و`performance` و`architecture` و`repair` و`tests` و`judge`. |
| `--pipeline` | ملف خطة JSON يحدد الوكلاء وترتيبهم. |
| `--dry-run` | يتحقق من الخطة ويعرضها دون تشغيل شيء. |
| `--goal` | ما يجب أن ينتبه إليه الوكلاء، في جملة واحدة. |
| `--full` | يشغّل أيضًا اختبارات المشروع في Docker. |
| `--model` | يستخدم الذكاء الاصطناعي. يرسل كودك إلى خدمة الذكاء الاصطناعي ويستخدم ميزانيتك. |
| `--gate` | يعيد رمز الخروج 2 عندما لا تكون النتيجة ناجحة. |
| `--min-score` | أقل درجة ناجحة مع `--gate`. الافتراضي: `80`. |
| `--json` | يعرض النتيجة كاملة بصيغة JSON. |

```sh
islam space orchestrator run --repo ./my-project
islam space orchestrator run --project PROJECT_ID --model --goal "Fix the checkout total"
islam space orchestrator run --repo . --gate --min-score 80
```

### status

يعرض فحوصات تحليل ونتائجه.

```text
islam space orchestrator status [RUN_ID]
```

| الخيار | ما يفعله |
|---|---|
| `RUN_ID` | معرّف التحليل، أو بدايته إن كانت فريدة. الافتراضي: آخر تحليل. |

### history

يعرض قائمة التحليلات السابقة.

```text
islam space orchestrator history [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `--limit`, `-n` | عدد التحليلات المعروضة. الافتراضي: `10`. |

### projects

يعرض قائمة المشاريع المفتوحة ومعرّفاتها.

```text
islam space orchestrator projects
```

### patch

يصدّر التغييرات المقترحة كملف patch.

```text
islam space orchestrator patch [RUN_ID] [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `RUN_ID` | معرّف التحليل، أو بدايته إن كانت فريدة. الافتراضي: آخر تحليل. |
| `--output`, `-o` | يكتب التغييرات في ملف جديد. |

```sh
islam space orchestrator patch -o fix.patch
```

### report

يكتب تقرير HTML مستقلًا، وفيه التغييرات المقترحة.

```text
islam space orchestrator report [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `--run-id` | معرّف التحليل، أو بدايته إن كانت فريدة. الافتراضي: آخر تحليل. |
| `--html` | HTML هو التنسيق الوحيد، فلا حاجة إلى هذا الخيار. |
| `--output`, `-o` | الملف الجديد الذي يُكتب. الافتراضي: `report-RUN_ID.html`. |

```sh
islam space orchestrator report --run-id RUN_ID -o review.html
```

### gate

يبيّن هل نجح تحليل محفوظ. رمز الخروج 2 يعني HOLD.

```text
islam space orchestrator gate [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `--run-id` | معرّف التحليل، أو بدايته إن كانت فريدة. الافتراضي: آخر تحليل. |
| `--min-score` | أقل درجة ناجحة. الافتراضي: `80`. |

```sh
islam space orchestrator gate --run-id RUN_ID --min-score 90
```

## الحفظ في مجلدك

تعمل هذه الأوامر على مجلد مرتبط. انظر [حفظ الإصلاحات في مجلدك](/guides/save-fixes/).

### workspace link

يربط مجلدًا محليًا ويصنع منه نسخة جديدة، بعد التأكيد.

```text
islam space orchestrator workspace link FOLDER
```

| الخيار | ما يفعله |
|---|---|
| `FOLDER` | المسار الكامل لمجلد مشروع موجود على هذا الحاسوب. |

```sh
islam space orchestrator workspace link "D:\Projects\shop"
```

### workspace status

يبيّن هل المشروع مرتبط، وهل تطابق نسخته المجلد.

```text
islam space orchestrator workspace status PROJECT_ID [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `PROJECT_ID` | معرّف المشروع. شغّل `projects` لتراه. |
| `--json` | يعرض JSON بدل النص. |

### workspace preview

لا يكتب شيئًا. يتحقق من التحليل على حدة ويعرض بالضبط ما سيُكتب.

```text
islam space orchestrator workspace preview RUN_ID [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `RUN_ID` | معرّف التحليل، أو بدايته إن كانت فريدة. |
| `--json` | يعرض JSON بدل النص. |

### workspace apply

يكتب في المجلد المرتبط تحليلًا تم التحقق منه ومعاينته، بعد تأكيد مكتوب.

```text
islam space orchestrator workspace apply RUN_ID [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `RUN_ID` | معرّف التحليل، أو بدايته إن كانت فريدة. |
| `--preview` | المعرّف الذي يعرضه `workspace preview`. مطلوب. |

### workspace history

يعرض عمليات الحفظ في مجلد مشروع مرتبط.

```text
islam space orchestrator workspace history PROJECT_ID [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `PROJECT_ID` | معرّف المشروع. شغّل `projects` لتراه. |
| `--json` | يعرض JSON بدل النص. |

### workspace rollback

يتراجع عن آخر حفظ. ويُرفض إن تغيّر أحد الملفات بعده.

```text
islam space orchestrator workspace rollback TRANSACTION_ID [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `TRANSACTION_ID` | معرّف عملية الحفظ، ويظهر عند الكتابة أو بالأمر `history`. |
| `--dry-run` | ينشئ معاينة للتراجع ويعرضها فقط. |
| `--preview` | المعرّف الذي يعرضه `--dry-run`. |

```sh
islam space orchestrator workspace rollback TRANSACTION_ID --dry-run
```

### workspace refresh

يقرأ المجلد من جديد بعد تغييرات من خارج البرنامج. وتبقى التحليلات السابقة وأدلتها.

```text
islam space orchestrator workspace refresh PROJECT_ID [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `PROJECT_ID` | معرّف المشروع. شغّل `projects` لتراه. |
| `--replace-snapshot` | يلغي تعديلات النسخة غير الموجودة في المجلد. |

### workspace recover

يتراجع عن حفظ انقطع. وتبقى الملفات التي غيّرتها برامج أخرى ويُبلَّغ عنها.

```text
islam space orchestrator workspace recover PROJECT_ID [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `PROJECT_ID` | معرّف المشروع. شغّل `projects` لتراه. |
| `--resolve` | يقبل الملفات التي غيّرها برنامج آخر، بعد أن راجعتها. |

### workspace unlink

يلغي ربط المجلد بهذا المشروع. وتبقى الملفات والنسخ ونقاط الاستعادة.

```text
islam space orchestrator workspace unlink PROJECT_ID
```

| الخيار | ما يفعله |
|---|---|
| `PROJECT_ID` | معرّف المشروع. شغّل `projects` لتراه. |

### workspace pair

يعرض رمزًا يُستخدم مرة واحدة خلال 15 دقيقة، ويسمح بالحفظ من المتصفح.

```text
islam space orchestrator workspace pair
```

### workspace deps

يعرض بيئة اختبار Docker الخاصة بملف `requirements.txt` أو يبنيها. ولا يُثبَّت شيء على هذا الحاسوب.

```text
islam space orchestrator workspace deps PROJECT_ID [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `PROJECT_ID` | معرّف المشروع. شغّل `projects` لتراه. |
| `--build` | يوافق على صورة الاختبار ويبنيها. |

## البناء والتخطيط

### create

صف تغييرًا. توافق على الخطة، ثم تؤكد الكتابة. كل قرار منفصل عن الآخر.

```text
islam space orchestrator create GOAL [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `GOAL` | التغيير الذي تريده، في جملة واحدة. |
| `--folder` | مجلد مشروع موجود، يُربط ويُكتب فيه. مطلوب. |
| `--model` | يستخدم الذكاء الاصطناعي. يرسل كودك إلى خدمة الذكاء الاصطناعي ويستخدم ميزانيتك. |
| `--calls` | أقصى عدد لطلبات الذكاء الاصطناعي. أقل قيمة هي 5. |
| `--seconds` | حد اختياري لوقت العمل بالثواني. |

```sh
islam space orchestrator create "Add a tax function with tests" --folder "D:\Projects\shop" --model
```

### mission

ينشئ مهمة أو يعرض المهمات أو يعدّلها أو يوافق عليها أو يرفضها أو يستأنفها أو يلغيها أو يعيد تخطيطها. مع `--recipe autonomous --model`، يستخدم الإنشاء ميزانية الذكاء الاصطناعي لكتابة الخطة. واكتب معرّف المهمة مع `--key`.

```text
islam space orchestrator mission PROJECT_ID [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `PROJECT_ID` | معرّف المشروع. شغّل `projects` لتراه. |
| `--action` | `create` أو `list` أو `edit` أو `approve` أو `reject` أو `resume` أو `discard` أو `replan`. الافتراضي: `list`. |
| `--key` | معرّف المهمة. مطلوب لكل الإجراءات إلا `create` و`list`. |
| `--goal` | ما يجب بناؤه أو فحصه، حتى 1,200 حرف. |
| `--recipe` | `analysis` أو `autonomous` أو `notifications` أو `inventory`. الافتراضي: `analysis`. |
| `--model` | يستخدم الذكاء الاصطناعي. مطلوب مع `autonomous`، الذي يستخدم ميزانيتك منذ إنشاء الخطة. |
| `--full` | يشغّل اختبارات المشروع في Docker. |
| `--pause` | يتوقف قبل التحقق، لتنظر أولًا. للمهمات المحلية فقط. |
| `--pipeline` | خطة JSON تحل محل الخطة المقترحة، مع `edit`. |
| `--seconds` | حد وقت العمل بالثواني. لا حد افتراضيًا. |
| `--calls` | أقصى عدد لطلبات الذكاء الاصطناعي. لا حد افتراضيًا. |

```sh
islam space orchestrator mission PROJECT_ID --action create --recipe autonomous --model --goal "Add a tax function"
islam space orchestrator mission PROJECT_ID --action approve --key MISSION_ID
```

### plan

يضع خطة فقط. ويمكنه كتابتها في ملف JSON قابل للتعديل.

```text
islam space orchestrator plan PROJECT_ID GOAL [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `PROJECT_ID` | معرّف المشروع. شغّل `projects` لتراه. |
| `GOAL` | ما تريد تحقيقه، في جملة واحدة. |
| `--model` | يجهّز الخطة لتحليل بالذكاء الاصطناعي. |
| `--output` | ملف جديد للخطة، لتعدّله وتستخدمه مع `run --pipeline`. |

```sh
islam space orchestrator plan PROJECT_ID "Make the search faster" --output plan.json
```

## المشروع

### graph

يعرض الدوال والارتباطات بين الملفات وما قد يتأثر بأي تغيير. ويقبل ملف JSON من Graphify.

```text
islam space orchestrator graph PROJECT_ID [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `PROJECT_ID` | معرّف المشروع. شغّل `projects` لتراه. |
| `--focus` | الملف أو الدالة التي توضع في الوسط. |
| `--query` | يبحث في الملفات والدوال واللغات. |
| `--depth` | عدد الارتباطات التي يتابعها من الوسط. الافتراضي: `2`. |
| `--offset` | يتخطى هذا العدد من النتائج، لقراءة الصفحة التالية. الافتراضي: `0`. |
| `--graphify` | ملف JSON من Graphify يُدمج مع الخريطة. |

```sh
islam space orchestrator graph PROJECT_ID --focus shop/orders.py
```

### memory

قواعد المشروع: عرضها وإضافتها وتعديلها، واستخدام اقتراح كقاعدة (`pin`)، وحذفها (`forget`).

```text
islam space orchestrator memory PROJECT_ID [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `PROJECT_ID` | معرّف المشروع. شغّل `projects` لتراه. |
| `--action` | `list` أو `add` أو `edit` أو `pin` أو `forget`. الافتراضي: `list`. |
| `--text` | القاعدة أو الملاحظة، حتى 400 حرف. مع `protect`: مسار ملف أو مجلد. |
| `--key` | معرّف عنصر موجود، مع `edit` و`pin` و`forget`. |
| `--kind` | `rule` (قاعدة) أو `protect` (حماية) أو `note` (ملاحظة) أو `suggestion` (اقتراح). الافتراضي: `rule`. |
| `--expires` | آخر يوم، وهو اختياري، مثل `2030-12-31`. ينتهي العمل بالقاعدة عند منتصف الليل (UTC). |

```sh
islam space orchestrator memory PROJECT_ID --action add --kind protect --text payments/
```

### apply

يطبّق كل التغييرات التي تم التحقق منها، على النسخة داخل البرنامج فقط.

```text
islam space orchestrator apply RUN_ID
```

| الخيار | ما يفعله |
|---|---|
| `RUN_ID` | معرّف التحليل، أو بدايته إن كانت فريدة. |

### rollback

يتراجع عن آخر تغيير طُبّق على النسخة.

```text
islam space orchestrator rollback RUN_ID
```

| الخيار | ما يفعله |
|---|---|
| `RUN_ID` | معرّف التحليل، أو بدايته إن كانت فريدة. |

## الحساب

### login

يسجّل دخولك لاستخدام الذكاء الاصطناعي. يطلب الرمز الذي أُعطي لك، ويحفظه في مخزن كلمات المرور في هذا الحاسوب.

```text
islam space orchestrator login
```

### logout

يسجّل خروجك من هذا الحاسوب. ويبقى الحساب ومشاريعه.

```text
islam space orchestrator logout
```

### usage

يبيّن هل حسابك نشط، ويعرض تحليلات اليوم بالذكاء الاصطناعي وإنفاقه.

```text
islam space orchestrator usage
```

## لوحة المتصفح في الخلفية

### islam server start

يشغّل لوحة المتصفح في الخلفية.

```text
islam server start [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `--port` | المنفذ على هذا الحاسوب. الافتراضي: `9000`. |

### islam server status

يبيّن هل تعمل اللوحة، ويعرض عنوانها.

```text
islam server status
```

### islam server logs

يعرض آخر رسائل اللوحة التي تعمل في الخلفية.

```text
islam server logs [OPTIONS]
```

| الخيار | ما يفعله |
|---|---|
| `--lines` | عدد السطور المعروضة. الافتراضي: `30`. |

### islam server restart

يوقف اللوحة ثم يشغّلها على المنفذ نفسه.

```text
islam server restart
```

### islam server stop

يوقف اللوحة التي تعمل في الخلفية.

```text
islam server stop
```

## للمحررات

### editor

جسر JSON محلي لمحرر كود. يقرأ نسخة واحدة من المشروع من الإدخال القياسي.

```text
islam space orchestrator editor
```
