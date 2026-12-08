;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta

(INPUT DB db)
(INPUT MIN-SUPPORT 1)
(INPUT MAX-SIZE 2)
(INPUT SUPPORT-MODE cached)

(pattern 0 (parent $x $y))
