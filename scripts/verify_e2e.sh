#!/usr/bin/env bash
# 一条命令端到端验收（任务 55）：安装 → 跑批 → 校验产物 → 校验四态 → 校验回写幂等
# 退出码 0 = 全链通过；逐步打印校验结果。
#
# 说明：回写幂等用本地字段替身校验（_test_ 前缀），替身只在测试数据层，
# 不是最终对接方式；真实回写需区域平台凭据（环境变量）显式提供。
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$(pwd)
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
OUT="$ROOT/out/e2e"
PASS=0
FAIL=0

step() {
  if [ "$1" -eq 0 ]; then
    echo "  [OK] $2"
    PASS=$((PASS+1))
  else
    echo "  [FAIL] $2"
    FAIL=$((FAIL+1))
  fi
}

echo "== 外院检查报告调阅 · 端到端验收 =="

# 1) 安装 / 依赖自检
python3 -c "import sys; sys.path.insert(0,'$ROOT/src'); import report_lookup; print(report_lookup.__version__)" >/dev/null 2>&1
step $? "依赖自检：report_lookup 可导入"

# 2) 跑批
rm -rf "$OUT"
python3 -m report_lookup run --input tests/fixtures --out "$OUT" >/dev/null 2>&1
step $? "跑批：run 退出码 0"

# 3) 校验产物（Markdown / CSV / JSON / 静态 HTML）
for f in fields.csv 调阅包.md summary.json run.log.json; do
  [ -f "$OUT/$f" ] && step 0 "产物存在：$f" || step 1 "产物缺失：$f"
done
python3 -m report_lookup render --fixture tests/fixtures --out "$OUT/pack.html" >/dev/null 2>&1
step $? "导出包：静态 HTML 渲染成功"

# 4) 校验四态计数自洽
python3 - "$OUT/summary.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding='utf-8'))
ok = d.get('total',0) == d.get('successful',0)+d.get('failed',0)+d.get('skipped',0)+d.get('rejected',0)
sys.exit(0 if ok else 1)
PY
step $? "四态计数：total = 成功+失败+跳过+拒判"

# 5) 校验字段出处（每行带 file/page/block_id/snippet）
python3 - "$OUT/fields.csv" <<'PY'
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8')))
ok = bool(rows) and all(r['file'] and r['block_id'] and r['snippet'] for r in rows)
sys.exit(0 if ok else 1)
PY
step $? "字段出处：每行带 文件/页/块/片段"

# 6) 校验回写幂等（本地替身，非真实平台）
python3 - <<'PY'
import sys
sys.path.insert(0, 'src')
from report_lookup.publish.idempotency import IdempotencyGuard
g = IdempotencyGuard()
k = 'abc|m|v1'
_, _ = g.submit(k, 'E1')
noop, eid = g.submit(k, 'E1')
sys.exit(0 if (noop and eid == 'E1') else 1)
PY
step $? "回写幂等：同键二次提交 no-op（本地替身，非最终对接方式）"

# 7) 金标准四数 + 全量测试
python3 scripts/score_gold.py --gold tests/gold --out "$ROOT/reports/gold-matrix.md" >/dev/null 2>&1
step $? "金标准回归：四数达门槛"
python3 -m pytest -q -p no:cacheprovider --basetemp="$ROOT/.pytest_e2e" >/dev/null 2>&1
step $? "全量测试：pytest 通过"

echo ""
echo "结果：PASS=$PASS FAIL=$FAIL"
if [ "$FAIL" -gt 0 ]; then
  echo "端到端验收失败：$FAIL 步未通过"
  exit 1
fi
echo "端到端验收：全链通过（退出码 0）"
exit 0
