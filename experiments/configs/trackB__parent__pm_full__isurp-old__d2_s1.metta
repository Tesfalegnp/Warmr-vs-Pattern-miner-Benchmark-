;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/candidate-patterns.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/iterative-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/frequent-pattern-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/miner/pattern-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/surp.metta
;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/isurp-old.metta
;; TEST-STEPS 500000

(INPUT DB db)
(INPUT DB-SIZE 5)
(INPUT NORMALIZATION TRUE)
(INPUT MIN-SUPPORT 1)
(INPUT MAX-SIZE 2)
(INPUT SUPPORT-MODE cached)
(INPUT SURP-MODE isurp-old)

(run-pattern-miner (parent $x $y))
(exec (freq f000 call-pattern-miner)
  (, (run-pattern-miner $rp)
     (DEF pattern-miner-fn $pm-p $pm-t))
  (O (+ (exec (freq f001 run-pattern-miner) $pm-p $pm-t))))
