;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/candidate-patterns.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/iterative-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/frequent-pattern-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/miner/pattern-miner.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/surp.metta
;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/isurp/components/bootstrap-partitions.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/isurp/components/block-support.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/isurp/components/abstractness-sort.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/isurp/components/eq-prob.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/isurp/components/pro-prob-wout-joint.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/isurp/components/ji-prob-est.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/isurp/components/do-ji-prob.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/isurp/components/emp-prob-pbs.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/isurp/isurp.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/truth-values/est/truth-value-defs.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/truth-values/est/beta-distribution.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/truth-values/est/average-tv.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/truth-values/emp/emp-tv.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/truth-values/emp/block-tv.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/truth-values/est/pro-tv-wout-joint.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/truth-values/est/ji-tv-est.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/truth-values/est/do-ji-tv-est.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/truth-values/est/est-tv.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/jsd/beta-cdf.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/jsd/average-cdf.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/jsd/kld.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/jsd/do-jsd.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/surp/jsd/jsd-surprisingness.metta
;; TEST-STEPS 500000

(INPUT DB db)
(INPUT DB-SIZE 100)
(INPUT NORMALIZATION TRUE)
(INPUT MIN-SUPPORT 2)
(INPUT MAX-SIZE 2)
(INPUT SUPPORT-MODE cached)
(INPUT SURP-MODE jsd)

(run-pattern-miner (HasSkill $x $y))
(run-pattern-miner (LivesIn $x $y))
(run-pattern-miner (MemberOf $x $y))
(exec (freq f000 call-pattern-miner)
  (, (run-pattern-miner $rp)
     (DEF pattern-miner-fn $pm-p $pm-t))
  (O (+ (exec (freq f001 run-pattern-miner) $pm-p $pm-t))))
