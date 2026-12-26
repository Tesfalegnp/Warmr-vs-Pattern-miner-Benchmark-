;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/candidate-patterns.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/iterative-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/frequent-pattern-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/miner/pattern-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/surp.metta
;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta
;; TEST-STEPS 500000

(INPUT DB db)
(INPUT DB-SIZE 1000)
(INPUT NORMALIZATION TRUE)
(INPUT MIN-SUPPORT 5)
(INPUT MAX-SIZE 1)
(INPUT SUPPORT-MODE cached)
(INPUT SURP-MODE none)

(run-pattern-miner (Parent $x $y))
(run-pattern-miner (Friend $x $y))
(run-pattern-miner (WorksWith $x $y))
(run-pattern-miner (MemberOf $x $y))
(run-pattern-miner (LivesIn $x $y))
(run-pattern-miner (HasSkill $x $y))
(exec (freq f000 call-pattern-miner)
  (, (run-pattern-miner $rp)
     (DEF pattern-miner-fn $pm-p $pm-t))
  (O (+ (exec (freq f001 run-pattern-miner) $pm-p $pm-t))))
