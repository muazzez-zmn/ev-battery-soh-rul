#!/usr/bin/env bash
# Gerçek veri akışı: adaptör raporları → EDA → öznitelikler → benchmark.
# CI'da .github/workflows/real-data.yml tarafından çalıştırılır; yerelde de aynı şekilde kullanılabilir:
#   scripts/real_data.sh "nasa calce" "report eda features benchmark errors" data/raw
# Bir aşama başarısız olsa da sonrakiler denenir; her aşamanın günlüğü reports/real/<aşama>.log dosyasındadır.
set -uo pipefail

DATASETS="${1:-nasa calce}"
STAGES="${2:-report eda features benchmark errors adaptation package summary}"
ROOT="${3:-data/raw}"
OUT=reports/real
mkdir -p "$OUT"
STATUS="$OUT/status.md"
{
  echo "# Gerçek veri akışı"
  echo
  echo "- Zaman (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "- Commit: ${GITHUB_SHA:-$(git rev-parse HEAD 2>/dev/null || echo yerel)}"
  echo "- Veri setleri: $DATASETS; aşamalar: $STAGES"
  echo
  echo "| Aşama | Durum | Süre (s) |"
  echo "|---|---|---|"
} >"$STATUS"

run() {
  local name="$1"; shift
  local t0=$SECONDS
  echo "::group::$name"
  if "$@" >"$OUT/$name.log" 2>&1; then
    echo "| $name | ✅ | $((SECONDS - t0)) |" >>"$STATUS"
  else
    echo "| $name | ❌ ([günlük]($name.log)) | $((SECONDS - t0)) |" >>"$STATUS"
  fi
  tail -n 60 "$OUT/$name.log"
  echo "::endgroup::"
}

has() { [[ " $STAGES " == *" $1 "* ]]; }

if has report; then
  for ds in $DATASETS; do
    extra=()
    [[ "$ds" == "severson" ]] && extra=(--no-verify)  # Severson dosyalarının SHA-256 değeri manifestte henüz yok
    if [[ "$ds" == "nasa" ]]; then  # tüm 34 hücre; README dışı protokoller veriden çıkarılır
      read -r -a nasa_cells <<<"$(python -c "from src.splits import cells_from_manifest as c; print(' '.join(c()['nasa']))")"
      extra=(--allow-unverified --cells "${nasa_cells[@]}" --compare B0005 B0006)
    fi
    run "report_$ds" python -m src.data.adapters."$ds" report --data-root "$ROOT" --out "reports/data/$ds" "${extra[@]}"
  done
fi
has eda && run eda python -m src.analysis.eda run --datasets $DATASETS --data-root "$ROOT"
has features && run features python -m src.features.build --datasets $DATASETS --data-root "$ROOT" --out reports/real/features
# BENCH_ARGS: isteğe bağlı ek benchmark argümanları (ör. --sequence-families cross_domain_zero_shot)
has benchmark && run benchmark python -m src.benchmark run --features reports/real/features --out reports/benchmark --save-models ${BENCH_ARGS:-}
has errors && run errors python -m src.analysis.errors --benchmark reports/benchmark --features reports/real/features --out reports/errors
has adaptation && run adaptation python -m src.adaptation --features reports/real/features --out reports/adaptation
has package && run package python -m src.serve.package --features reports/real/features --out reports/package
has summary && run summary python -m src.results --features reports/real/features --benchmark reports/benchmark --errors reports/errors --out reports/results.md

echo >>"$STATUS"
exit 0
