;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/expressiveness_tests/runners/c7_facts.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta

(INPUT DB db)
(INPUT MIN-SUPPORT 1)
(INPUT MAX-SIZE 1)
(INPUT SUPPORT-MODE cached)

(pattern 0 (Relation $x $y))
