#!/bin/sh
# Redraw the terminal pictures from real runs. Run from the repo root.
set -e
draw="python3 skills/readme-visuals/scripts/terminal_svg.py"
$draw -o assets/demo-csv.svg --animate --title csv-detective --highlight '!' --prompt "profile_csv.py orders.csv" -- \
  python3 skills/csv-detective/scripts/profile_csv.py examples/orders.csv
$draw -o assets/demo-flaky.svg --title root-cause --highlight '^Flaky' --prompt "repeat.py -n 40 -- python3 flaky_test.py" -- \
  python3 skills/root-cause/scripts/repeat.py -n 40 -- python3 examples/flaky_test.py
$draw -o assets/demo-contrast.svg --title accessible-palette --highlight 'nearest fix' --prompt "contrast.py --css theme.css" -- \
  python3 skills/accessible-palette/scripts/contrast.py --css examples/theme.css
$draw -o assets/demo-i18n.svg --title i18n-sync --highlight '^  error' --prompt "i18n_check.py locales/" -- \
  python3 skills/i18n-sync/scripts/i18n_check.py examples/locales
