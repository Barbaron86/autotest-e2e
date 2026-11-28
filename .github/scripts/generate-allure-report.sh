#!/usr/bin/env bash
set -euo pipefail

: "${PAGES_BASE_URL:?PAGES_BASE_URL is required}"

results="diagnostics/allure-results"
published_ids="previous-site/published-artifacts.txt"
run_folder="$GITHUB_RUN_NUMBER-$RESULTS_ARTIFACT_ID"
report_dir="site/runs/$run_folder"
base_url="${PAGES_BASE_URL%/}"
report_url="$base_url/runs/$run_folder/"

if [[ ! "$run_folder" =~ ^[0-9]+-[0-9]+$ ]]; then
  echo "Invalid GitHub run number or diagnostics artifact ID." >&2
  exit 1
fi

mkdir site
if [[ -f "$published_ids" ]] && grep -Fxq -- "$RESULTS_ARTIFACT_ID" "$published_ids"; then
  cp -R previous-site/{runs,history,index.html,published-artifacts.txt} site/
  test -s site/index.html
  if [[ ! -s "$report_dir/index.html" ]]; then
    report_url="$base_url/"
  fi
  printf 'Artifact %s already recorded in Allure history.\n' "$RESULTS_ARTIFACT_ID"
  printf 'url=%s\n' "$report_url" >> "$GITHUB_OUTPUT"
  exit 0
fi

if ! compgen -G "$results/*-result.json" > /dev/null; then
  echo "No Allure result files found." >&2
  exit 1
fi

for result in "$results"/*-result.json; do
  if ! jq -es 'length == 1 and (.[0] | type == "object")' "$result" > /dev/null; then
    printf 'Invalid Allure result JSON: %s (expected one JSON object).\n' "$result" >&2
    exit 1
  fi
done

if [[ -d previous-site/history ]]; then
  mkdir -p "$results/history"
  cp -R previous-site/history/. "$results/history/"

  # The current report takes one of the 20 trend slots.
  history="$results/history/history.json"
  trend="$results/history/history-trend.json"
  if [[ -s "$history" && -s "$trend" ]]; then
    jq --slurpfile trend "$trend" '
      ($trend[0][:19] | map(.reportUrl | strings | rtrimstr("/"))) as $keep
      | map_values(.items |= map(
          (.reportUrl // "" | sub("#.*$"; "") | sub("/+$"; "")) as $url
          | if ($url | test("/runs/[0-9]+-[0-9]+$")) and ($keep | index($url) == null)
            then del(.reportUrl) else . end
        ))' "$history" > "$history.tmp"
    mv "$history.tmp" "$history"
  fi
fi

jq -n \
  --arg buildUrl "$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID" \
  --arg buildName "CI #$GITHUB_RUN_NUMBER (attempt $GITHUB_RUN_ATTEMPT)" \
  --arg reportUrl "${report_url%/}" \
  --argjson buildOrder "$((GITHUB_RUN_NUMBER * 1000 + GITHUB_RUN_ATTEMPT))" \
  '{name: "GitHub Actions", type: "github", $buildUrl, $buildName, $reportUrl, $buildOrder}' \
  > "$results/executor.json"

mkdir -p site/runs
allure generate "$results" --clean -o "$report_dir"
test -s "$report_dir/index.html"
if ! total=$(jq -er '.statistic.total | select(type == "number" and . > 0)' "$report_dir/widgets/summary.json"); then
  echo "Allure produced a report without valid test results." >&2
  exit 1
fi
cp -R "$report_dir/history" site/history

# Allure 2 keeps the latest 20 trend entries in generation order.
retained=$(jq -r '[.[] | .reportUrl | strings | capture("/runs/(?<folder>[0-9]+-[0-9]+)/?$").folder] | unique[]' \
  site/history/history-trend.json)
while IFS= read -r folder; do
  if [[ -n "$folder" && "$folder" != "$run_folder" ]]; then
    if [[ ! -s "previous-site/runs/$folder/index.html" ]]; then
      printf 'Previous report %s is missing from gh-pages.\n' "$folder" >&2
      exit 1
    fi
    cp -R -- "previous-site/runs/$folder" site/runs/
  fi
done <<< "$retained"

if [[ -f "$published_ids" ]]; then
  cp "$published_ids" site/published-artifacts.txt
fi
printf '%s\n' "$RESULTS_ARTIFACT_ID" >> site/published-artifacts.txt
printf '<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=./runs/%s/">\n' \
  "$run_folder" > site/index.html
printf 'Allure report generated for %s tests.\n' "$total"
printf 'url=%s\n' "$report_url" >> "$GITHUB_OUTPUT"
