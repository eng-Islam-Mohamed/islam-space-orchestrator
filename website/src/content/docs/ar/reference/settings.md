---
title: الإعدادات ومتغيرات البيئة
description: ما يمكنك تغييره في البرنامج، والمتغيرات للاستخدام المتقدم.
---

## الإعدادات داخل البرنامج

افتح **Settings** (الإعدادات)، أو اضغط <kbd>6</kbd> في الطرفية. تتشارك الطرفية والمتصفح هذه الاختيارات.

| الإعداد | الاختيارات |
|---|---|
| **AI agents** | وكلاء الذكاء الاصطناعي: تشغيل أو إيقاف. وهم مفعّلون تلقائيًا عندما تسجل الدخول. |
| **Your project's tests** | اختبارات مشروعك: **When Docker is ready** (عندما يكون Docker جاهزًا، وهو الافتراضي) أو **Always** (دائمًا) أو **Never** (أبدًا) |
| **New versions** | الإصدارات الجديدة: تشغيل (وهو الافتراضي) أو إيقاف. يبحث البرنامج مرة في اليوم عن إصدار أحدث ويخبرك به. ولا يحدّث نفسه أبدًا. في الطرفية: **Tell me about new versions** (أخبرني بالإصدارات الجديدة). |

![صفحة Settings وفيها اختيارات وكلاء الذكاء الاصطناعي واختبارات المشروع والإصدارات الجديدة](../../../../assets/shots/settings.jpg)

للطرفية خياران إضافيان عند تشغيلها: يوقف `--no-motion` الحركات، ويستخدم `--text-art` نصًا بدل الصور. وللمتصفح مظهر فاتح ومظهر داكن.

## متغيرات البيئة

لا تحتاج إليها في الاستخدام العادي.

| المتغير | ما يفعله | الافتراضي |
|---|---|---|
| `ISLAM_ORCHESTRATOR_HOME` | المجلد الذي يحتفظ فيه البرنامج ببياناته | [انظر التخزين](/how-it-works/storage/) |
| `ISLAM_REVIEW_BATCHES` | عدد أجزاء المشروع الكبير التي يقرؤها كل وكيل مراجعة. `0` تعني كل الأجزاء. | `12` |
| `ISLAM_DISABLE_DISK_WRITES` | اضبطه على `1` لمنع الحفظ في المجلدات | غير مضبوط |
| `ISLAM_PYTHON_TEST_IMAGE` | صورة Docker لاختبارات Python | `python:3.12-slim` |
| `ISLAM_NODE_TEST_IMAGE` | صورة Docker لاختبارات JavaScript | `node:22-slim` |
| `ISLAM_JAVA_TEST_IMAGE` | صورة Docker لاختبارات Java | `maven:3-eclipse-temurin-21` |
| `ISLAM_C_TEST_IMAGE` | صورة Docker لاختبارات C | `gcc:14` |

### اضبط متغيرًا

في PowerShell، لكل نافذة جديدة:

```powershell
setx ISLAM_ORCHESTRATOR_HOME "D:\IslamSpace"
```

على Linux أو macOS، للنافذة الحالية:

```sh
export ISLAM_ORCHESTRATOR_HOME="$HOME/islam-space"
```

:::caution
القيمة الأكبر في `ISLAM_REVIEW_BATCHES` تجعل التحليلات بالذكاء الاصطناعي أطول وأغلى.
:::
