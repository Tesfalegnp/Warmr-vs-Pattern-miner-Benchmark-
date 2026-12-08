;; TEST-AUX /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta
;; TEST-AUX /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta

(INPUT DB db)
(INPUT MIN-SUPPORT 2)
(INPUT MAX-SIZE 1)
(INPUT SUPPORT-MODE cached)

(pattern 0 (Parent $x $y))
(pattern 0 (Friend $x $y))
(pattern 0 (WorksWith $x $y))
(pattern 0 (MemberOf $x org_00))
(pattern 0 (MemberOf $x org_01))
(pattern 0 (MemberOf $x org_02))
(pattern 0 (LivesIn $x city_00))
(pattern 0 (LivesIn $x city_01))
(pattern 0 (LivesIn $x city_02))
(pattern 0 (HasSkill $x ai))
(pattern 0 (HasSkill $x db))
(pattern 0 (HasSkill $x logic))
(pattern 0 (HasSkill $x math))
(pattern 0 (HasSkill $x mining))
(pattern 0 (HasSkill $x prolog))
(pattern 0 (HasSkill $x python))
(pattern 0 (HasSkill $x rust))
