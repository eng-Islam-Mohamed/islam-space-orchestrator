---
title: اللغات المدعومة
description: ما يستطيع البرنامج فعله في كل لغة برمجة.
---

| اللغة | مراجعة وإصلاح بالذكاء الاصطناعي | يتحقق أن الكود قابل للقراءة | يشغّل اختباراتك |
|---|---|---|---|
| Python | نعم | نعم | نعم: `unittest` و`pytest` |
| JavaScript, JSX | نعم | نعم | نعم: `node --test` |
| TypeScript, TSX | نعم | نعم | لا |
| Java | نعم | لا | نعم: Maven |
| C | نعم | لا | نعم: `make test` |
| C++, C#, Dart, Go, Kotlin, PHP, Ruby, Rust, Scala, Swift | نعم | لا | لا |
| Vue, Svelte, Astro, HTML, CSS, Sass, Less وقوالب الصفحات | نعم | لا | لا |
| SQL, Shell, PowerShell, Batch, Lua, Perl, R, Julia, Elixir, Erlang, Haskell, OCaml, F#, Clojure, Groovy, Visual Basic, Objective-C, MATLAB, Pascal, Fortran, COBOL, Ada, Assembly, Zig, Nim, Solidity, Verilog, VHDL, GraphQL, Terraform و[لغات أخرى](#less-common-languages) | نعم | لا | لا |
| دفاتر Jupyter | نعم | نعم | لا |

تُفحص ملفات JSON أيضًا بحثًا عن أخطاء في كتابتها.

في اللغات التي كُتب لها «لا» تحت «يتحقق أن الكود قابل للقراءة»، يراجع الوكلاء الكود ويصلحونه، لكن لا شيء يفحص طريقة كتابة النتيجة. عندها يقول البرنامج **No automatic check could read this code**. اقرأ التغييرات قبل أن تحفظها.

## لغات أقل شيوعًا

يقرأ الوكلاء أيضًا Crystal وD وNix وElm وLisp وScheme وProlog وTcl وAWK وHaxe وGDScript وQML وCoffeeScript ولغات Shader وملفات Protocol Buffers وArduino، وقوالب الصفحات مثل Twig وJinja وHandlebars وERB وEJS وRazor وJSP.

يعرف الذكاء الاصطناعي اللغات الشائعة أفضل من النادرة. فإن كانت لغتك نادرة، فاقرأ تغييراته بعناية أكبر.

## مع الفحص المحلي المجاني

دون ذكاء اصطناعي، يُبحث عن [الأنماط الخطرة المعروفة](/guides/check-security/#what-the-free-check-finds) في كل اللغات أعلاه. والإصلاح التلقائي الوحيد هو إضافة نقطتين ناقصتين في Python.

## الإعدادات والمستندات

ملفات مثل `.json` و`.toml` و`.yml` و`.xml` و`.md` و`.txt` جزء من نسخة العمل، لأن اختباراتك قد تحتاج إليها. ولا تُرسل إلى الذكاء الاصطناعي، ولا يحفظ البرنامج تغييرات فيها.
