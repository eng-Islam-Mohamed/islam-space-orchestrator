# Evals

We gave the agents code with errors that we planted, and checked what came back. This folder holds the faulty code, the repairs as they were recorded, and one script that counts the results again. It needs no AI, no key and no money.

```sh
python evals/run.py
python evals/run.py --docker
```

The first command needs only Python and takes a few seconds. The second one also builds and runs the code of 22 other languages, each in its own container. Docker downloads several gigabytes the first time. Add `--only Go PHP` to choose languages.

## Results

| Test | Faulty code | After the repair | Counted by |
|---|---|---|---|
| [Shop](shop), 19 planted bugs, first run | 0 bugs fixed, 1 of its 13 tests passes | 19 found, **18 fixed**, 12 of 13 tests pass | `run.py` |
| Shop, second run | the same | 19 found, **19 fixed**, 13 of 13 tests pass | `run.py` |
| [One file in each of 19 languages](planted), 112 planted errors | 0 fixed | **111 fixed** | `run.py`, in the recorded changes |
| [One file in each of 25 languages and formats](languages), run with a check of its behaviour | 0 of 22 right, 3 not run | **25 of 25 right** | `run.py --docker` |
| [14 rarer languages](rare) in one project | not measured | **13 of 14 right**, in two runs | recorded, see [limits](#limits) |

The free local check, which uses fixed rules and no AI, finds 3 of the 19 bugs of the shop.

One run of the shop cost $0.003 and took 84 to 101 seconds. One small file cost $0.0003 to $0.0007 and took 37 to 65 seconds. Each of these runs made 7 AI requests.

## What the tests changed in the app

| What we saw | What we changed in 0.7.8 | Before | After |
|---|---|---|---|
| The app gave a [repaired file](sample) 100 points, but 5 of its 11 behaviours were still wrong. FIXER had received only the first 400 characters of each review. | FIXER gets every line of the reviews. What JUDGE still finds goes back to FIXER. | 6 of 11 right | 11 of 11 right |
| With 14 faulty files in one run, FIXER forgot some of them. | FIXER gets at most 6 files at a time. The app counts the brackets in languages that it cannot check. | 8 of 14 right | 13 of 14 right, twice |

The cost of the first example stayed at $0.003. The runs of the second one cost $0.018 before, and $0.021 and $0.011 after.

## What was not fixed

- **Shop, first run:** an order for exactly the stock that is left is still refused. JUDGE did not notice it.
- **Java, in the 112 errors:** the average of an empty list gives the text `NaN`, not a clear message.
- **Rarer languages:** Lisp was wrong in one run and Tcl in the other.

## Limits

- We planted the errors ourselves, and we used the same files to improve the app. This is not an independent exam.
- Most tests ran once. An AI model can answer differently the next time, and the model behind the service can change. These results are from December 21 to 25, 2026.
- The 13 tests of the shop were part of the project, so the agents could read them.
- The checks of the 25 languages were written after the repairs. Where the task left a choice open, they accept what the agents chose.
- In the test with 112 errors, 10 languages were checked with a compiler or a parser. The other 9 were only read: Go, Rust, PHP, Ruby, Swift, Dart, Scala, Vue and Svelte.
- For the 14 rarer languages, only the faulty files and the results were kept, not the repaired files. `run.py` prints those results but cannot check them again.
- We did not measure how often the agents report a problem that is not there, and we did not compare the app with other tools.

## Files

| Path | Content |
|---|---|
| `run.py` | Counts everything again. It stops with an error when a result of the 25 languages is different. |
| `results.json` | Dates, versions, costs and times of the recorded runs |
| `shop/` | The faulty shop, both repairs, what each agent wrote, and `bugs.py` with one check for each bug |
| `sample/` | One faulty file, its repair by 0.7.7 and by 0.7.8, and 11 checks |
| `planted/` | 19 faulty files, the recorded changes, and `errors.json` with the 112 errors |
| `languages/` | 25 faulty files, their repairs, and one check for each |
| `rare/` | 14 faulty files |

The faulty files contain real security holes on purpose. Do not use them in a project.
