#!/bin/sh
# Redraw every picture in assets/demos from a real run. Run from the repo root.
# Needs Python 3 and Node 22+ (Node only runs the demo shop's own tests).
set -e
root=$PWD
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
shop=$tmp/shop
sh examples/make_demo_repo.sh "$shop" > /dev/null
(cd "$shop" && node --test --experimental-test-coverage --test-reporter=lcov --test-reporter-destination=lcov.info)

# draw SKILL PROMPT HIGHLIGHT FOLDER COMMAND...
draw() {
  skill=$1 prompt=$2 mark=$3 folder=$4
  shift 4
  (cd "$folder" && python3 "$root/skills/readme-visuals/scripts/terminal_svg.py" -o "$root/assets/demos/$skill.svg" \
    --title "$skill" --prompt "$prompt" --highlight "$mark" -- python3 "$root/skills/$skill/scripts/$1" $(shift; echo "$@")) &
}
draw root-cause "repeat.py -n 100 -- python3 flaky_test.py" "^Flaky" examples repeat.py -n 100 -- python3 flaky_test.py
draw csv-detective "profile_csv.py orders.csv" "!" examples profile_csv.py orders.csv
draw accessible-palette "contrast.py --css theme.css" "nearest fix" examples contrast.py --css theme.css
draw i18n-sync "i18n_check.py locales" "^  error" examples i18n_check.py locales
draw skill-forge "skill_lint.py clumsy-skill" "error:" examples skill_lint.py clumsy-skill
draw readme-visuals "svg_check.py clumsy-readme" "error:" examples svg_check.py clumsy-readme
draw codebase-map "map_repo.py ." "^(hubs|hotspots|entry)" "$shop" map_repo.py . --top 4
draw test-the-diff "diff_coverage.py lcov.info --base main" "never run" "$shop" diff_coverage.py lcov.info --base main
draw safe-to-publish "preflight.py . --history" "BLOCKERS|NOT safe" "$shop" preflight.py . --history
draw release-notes "collect_changes.py" "suggested|migration" "$shop" collect_changes.py --to main
draw agents-md "agents_md_check.py ." "^  line" "$shop" agents_md_check.py .
draw decision-record "adr.py list" "superseded" "$shop" adr.py list
wait
