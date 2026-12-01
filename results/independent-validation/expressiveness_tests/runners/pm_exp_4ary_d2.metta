;; TEST-AUX /home/hope/Projects/warmr-experiment/benchmarks/events-4ary.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta

(INPUT DB db)
(INPUT MIN-SUPPORT 1)
(INPUT MAX-SIZE 2)
(INPUT SUPPORT-MODE cached)

(pattern 0 (audit_log $u $a $d $s))
