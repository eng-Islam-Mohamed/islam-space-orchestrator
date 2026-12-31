npx --yes sass@1.83.0 --no-source-map style.scss > style.css && grep -q '#0a7d5a' style.css && grep -q '.button:hover' style.css && echo RIGHT
