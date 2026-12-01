;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta

(INPUT DB db)
(INPUT MIN-SUPPORT 5)
(INPUT MAX-SIZE 1)
(INPUT SUPPORT-MODE cached)

(pattern 0 (Parent $x $y))
(pattern 0 (Friend $x $y))
(pattern 0 (WorksWith $x $y))
