;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/results/unified-benchmark/expressiveness_and_oracles/expressiveness/runners/c7_facts.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/candidate-patterns.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/iterative-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/frequent-pattern-miner.metta

(INPUT DB db)
(INPUT MIN-SUPPORT 1)
(INPUT MAX-SIZE 1)
(INPUT SUPPORT-MODE cached)

(exec (freq f000 materialize-frequent-miner-facts)
  (, ($pred $a $b))
  (O (+ (FACT ($pred $a $b)))))

(run-frequent-pattern-miner run_0 (Relation $x $y))
(exec (freq f001 call-frequent-pattern-miner-0)
  (, (run-frequent-pattern-miner run_0 $pat)
     (DEF frequent-pattern-miner-fn $miner-p $miner-t))
  (O (+ (exec (freq f002 run-frequent-pattern-miner-0) $miner-p $miner-t))))

