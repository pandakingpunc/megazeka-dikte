#!/usr/bin/env bash
# Kullanim: bash briefs/paragraf_calistir.sh p01 p02 ...
cd "C:/Users/Superuser/Desktop/Projeler/megazeka-dikte"
for P in "$@"; do
  ODAK=$(grep -P "^$P\t" briefs/partiler.tsv | cut -f2)
  sed -e "s/{PARTI}/$P/g" -e "s/{ODAK}/$ODAK/g" briefs/sol-paragraf.md > "briefs/sol-paragraf-$P.md"
  codex exec -m gpt-6.2-sol -s workspace-write -C "$PWD" "briefs/sol-paragraf-$P.md dosyasini oku ve oradaki gorevi eksiksiz uygula." > "reports/ajan/sol-paragraf-$P.log" 2>&1 &
done
wait
for P in "$@"; do echo "$P: $(wc -l < data/kaynak/temiz_$P.jsonl 2>/dev/null || echo YOK) satir"; done
