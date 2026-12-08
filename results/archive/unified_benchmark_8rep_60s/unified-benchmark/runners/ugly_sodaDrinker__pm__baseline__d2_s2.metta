;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta

(INPUT DB db)
(INPUT MIN-SUPPORT 2)
(INPUT MAX-SIZE 2)
(INPUT SUPPORT-MODE cached)

(pattern 0 (Inheritance $x human))
(pattern 0 (Inheritance $x man))
(pattern 0 (Inheritance $x woman))
(pattern 0 (Inheritance $x ugly))
(pattern 0 (Inheritance $x sodaDrinker))
