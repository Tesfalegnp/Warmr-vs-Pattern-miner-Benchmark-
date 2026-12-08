;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/results/unified-benchmark/expressiveness_and_oracles/expressiveness/runners/c6_facts.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta

(INPUT DB db)
(INPUT MIN-SUPPORT 1)
(INPUT MAX-SIZE 2)
(INPUT SUPPORT-MODE cached)

(pattern 0 (Parent $x $y))
(pattern 0 (Friend $x $y))
