;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/candidate-patterns.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/iterative-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/frequent-pattern-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/miner/pattern-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/surp.metta
;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta
;; TEST-STEPS 500000

(INPUT DB db)
(INPUT DB-SIZE 100)
(INPUT NORMALIZATION TRUE)
(INPUT MIN-SUPPORT 2)
(INPUT MAX-SIZE 2)
(INPUT SUPPORT-MODE cached)
(INPUT SURP-MODE none)

(run-pattern-miner (HasSkill $x $y))
(run-pattern-miner (LivesIn $x $y))
(run-pattern-miner (MemberOf $x $y))
(exec (freq f000 call-pattern-miner)
  (, (run-pattern-miner $rp)
     (DEF pattern-miner-fn $pm-p $pm-t))
  (O (+ (exec (freq f001 run-pattern-miner) $pm-p $pm-t))))
