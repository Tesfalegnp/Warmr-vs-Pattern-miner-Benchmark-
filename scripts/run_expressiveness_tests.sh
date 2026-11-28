#!/usr/bin/env bash
set -euo pipefail

BENCH_DIR="/home/hope/Projects/warmr-pattern-miner-benchmark"
OUT_FILE="$BENCH_DIR/results/representation_tests.txt"
MORK_BIN="/home/hope/.local/bin/mork"

echo "=== Running Representation and Expressiveness Tests ===" > "$OUT_FILE"

# Test A: Basic relational chain Parent(X,Y), Parent(Y,Z)
echo "--- Test A: Basic Relational Chain ---" >> "$OUT_FILE"

# Test B: Constant Parent(Abel, Y)
echo "--- Test B: Constant Parent(Abel, Y) ---" >> "$OUT_FILE"
cat << 'EOT' > /tmp/test_b_warmr.metta
(candidate q_const_abel 1 ((parent (const abel) (var 1))) (((var 1) person)) root)
(candidate_pending_eval q_const_abel)
(positive_example abel)
(key_domain_pending_count)
EOT

# Test C: Repeated Variable Parent(X, X)
echo "--- Test C: Repeated Variable Parent(X, X) ---" >> "$OUT_FILE"
cat << 'EOT' > /tmp/test_c_facts.metta
(parent abel abel)
(parent abel hana)
(parent hana sami)
EOT
cat << 'EOT' > /tmp/test_c_pm.metta
;; TEST-AUX /tmp/test_c_facts.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/conjunction-expansion-triplet.metta
(INPUT MIN-SUPPORT 1)
(INPUT MAX-SIZE 1)
(pattern 0 (parent $x $x))
EOT
"$MORK_BIN" run /tmp/test_c_pm.metta --aux-path /tmp/test_c_facts.metta --aux-path /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta --aux-path /home/hope/Projects/Pattern-miner-mm2/src/conjunction-expansion-triplet.metta | grep "expanded-conjunct" >> "$OUT_FILE" 2>&1 || echo "PM Test C failed or skipped" >> "$OUT_FILE"

# Test G: Nested MeTTa Expression (Relation (Person Abel) (Person Hana))
echo "--- Test G: Nested MeTTa Expression ---" >> "$OUT_FILE"
cat << 'EOT' > /tmp/test_g_facts.metta
(Relation (Person Abel) (Person Hana))
(Relation (Person Hana) (Person Sami))
EOT
cat << 'EOT' > /tmp/test_g_pm.metta
;; TEST-AUX /tmp/test_g_facts.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/conjunction-expansion-triplet.metta
(INPUT MIN-SUPPORT 1)
(INPUT MAX-SIZE 1)
(pattern 0 (Relation $x $y))
EOT
"$MORK_BIN" run /tmp/test_g_pm.metta --aux-path /tmp/test_g_facts.metta --aux-path /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta --aux-path /home/hope/Projects/Pattern-miner-mm2/src/conjunction-expansion-triplet.metta | grep "expanded-conjunct" >> "$OUT_FILE" 2>&1 || echo "PM Test G failed or skipped" >> "$OUT_FILE"

cat "$OUT_FILE"
