;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/candidate-patterns.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/iterative-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/frequent-pattern-miner.metta

(INPUT DB db)
(INPUT MIN-SUPPORT 5)
(INPUT MAX-SIZE 1)
(INPUT SUPPORT-MODE cached)

(exec (freq f000 materialize-frequent-miner-facts)
  (, ($pred $a $b))
  (O (+ (FACT ($pred $a $b)))))

(run-frequent-pattern-miner run_0 (Parent $x $y))
(exec (freq f001 call-frequent-pattern-miner-0)
  (, (run-frequent-pattern-miner run_0 $pat)
     (DEF frequent-pattern-miner-fn $miner-p $miner-t))
  (O (+ (exec (freq f002 run-frequent-pattern-miner-0) $miner-p $miner-t))))

(run-frequent-pattern-miner run_1 (Friend $x $y))
(exec (freq f001 call-frequent-pattern-miner-1)
  (, (run-frequent-pattern-miner run_1 $pat)
     (DEF frequent-pattern-miner-fn $miner-p $miner-t))
  (O (+ (exec (freq f002 run-frequent-pattern-miner-1) $miner-p $miner-t))))

(run-frequent-pattern-miner run_2 (WorksWith $x $y))
(exec (freq f001 call-frequent-pattern-miner-2)
  (, (run-frequent-pattern-miner run_2 $pat)
     (DEF frequent-pattern-miner-fn $miner-p $miner-t))
  (O (+ (exec (freq f002 run-frequent-pattern-miner-2) $miner-p $miner-t))))

(run-frequent-pattern-miner run_3 (MemberOf $x $y))
(exec (freq f001 call-frequent-pattern-miner-3)
  (, (run-frequent-pattern-miner run_3 $pat)
     (DEF frequent-pattern-miner-fn $miner-p $miner-t))
  (O (+ (exec (freq f002 run-frequent-pattern-miner-3) $miner-p $miner-t))))

(run-frequent-pattern-miner run_4 (LivesIn $x $y))
(exec (freq f001 call-frequent-pattern-miner-4)
  (, (run-frequent-pattern-miner run_4 $pat)
     (DEF frequent-pattern-miner-fn $miner-p $miner-t))
  (O (+ (exec (freq f002 run-frequent-pattern-miner-4) $miner-p $miner-t))))

(run-frequent-pattern-miner run_5 (HasSkill $x $y))
(exec (freq f001 call-frequent-pattern-miner-5)
  (, (run-frequent-pattern-miner run_5 $pat)
     (DEF frequent-pattern-miner-fn $miner-p $miner-t))
  (O (+ (exec (freq f002 run-frequent-pattern-miner-5) $miner-p $miner-t))))

