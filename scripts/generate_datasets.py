#!/usr/bin/env python3
"""
generate_datasets.py
Deterministic Synthetic Relational Dataset Generator for WARMR vs Pattern Miner Benchmark.
Predicates:
  Parent(Person, Person)
  Friend(Person, Person)
  WorksWith(Person, Person)
  MemberOf(Person, Org)
  LivesIn(Person, Location)
  HasSkill(Person, Skill)
"""

import os
import random
import hashlib
import argparse

def generate_kb(seed, num_people, target_facts, out_dir, dataset_name):
    random.seed(seed)
    os.makedirs(out_dir, exist_ok=True)
    
    people = [f"person_{i:04d}" for i in range(num_people)]
    orgs = [f"org_{i:02d}" for i in range(max(3, num_people // 15))]
    locations = [f"city_{i:02d}" for i in range(max(3, num_people // 20))]
    skills = ["python", "rust", "prolog", "logic", "mining", "ai", "db", "math"]
    
    facts = set()
    
    # 1. High frequency & dense relations: LivesIn, MemberOf
    for p in people:
        loc = random.choice(locations)
        facts.add(("LivesIn", p, loc))
        org = random.choice(orgs)
        facts.add(("MemberOf", p, org))
        # Skills
        for s in random.sample(skills, k=random.randint(1, 3)):
            facts.add(("HasSkill", p, s))
            
    # 2. Relational chains & trees: Parent
    # Generate tree/dag structures
    for i in range(1, num_people):
        parent_idx = random.randint(0, i - 1)
        facts.add(("Parent", people[parent_idx], people[i]))
        if random.random() < 0.2 and parent_idx > 0:
            facts.add(("Parent", people[parent_idx - 1], people[i]))
            
    # 3. Symmetric/cyclic & dense relations: Friend, WorksWith
    while len(facts) < target_facts:
        p1, p2 = random.sample(people, 2)
        r = random.random()
        if r < 0.4:
            facts.add(("Friend", p1, p2))
            facts.add(("Friend", p2, p1)) # symmetric
        elif r < 0.7:
            facts.add(("WorksWith", p1, p2))
            facts.add(("WorksWith", p2, p1))
        elif r < 0.85:
            # high-degree hubs
            hub = people[0]
            facts.add(("Friend", hub, p1))
        else:
            facts.add(("Parent", p1, p2))
            
    # Sort facts for determinism
    fact_list = sorted(list(facts))[:target_facts]
    
    # Write metta facts
    facts_metta_path = os.path.join(out_dir, f"{dataset_name}.metta")
    with open(facts_metta_path, "w") as f:
        f.write(f";; Dataset: {dataset_name}\n;; Facts count: {len(fact_list)}\n;; Random seed: {seed}\n\n")
        for pred, a1, a2 in fact_list:
            f.write(f"({pred} {a1} {a2})\n")
            
    # Write WARMR keys (all people as positive examples)
    keys_metta_path = os.path.join(out_dir, f"{dataset_name}_keys.metta")
    with open(keys_metta_path, "w") as f:
        f.write(f";; Keys for {dataset_name}\n;; Total distinct people: {len(people)}\n\n")
        for p in people:
            f.write(f"(positive_example {p})\n")
            
    # Write WARMR bias
    bias_metta_path = os.path.join(out_dir, f"{dataset_name}_bias.metta")
    with open(bias_metta_path, "w") as f:
        f.write(f""";; Language bias for {dataset_name}
(modeh positive_example ((+ person)))
(mode_slot positive_example 1 (+ person))

(modeb Parent ((+ person) (- person)))
(mode_slot Parent 1 (+ person))
(mode_slot Parent 2 (- person))
(determination positive_example Parent)

(modeb Friend ((+ person) (- person)))
(mode_slot Friend 1 (+ person))
(mode_slot Friend 2 (- person))
(determination positive_example Friend)

(modeb WorksWith ((+ person) (- person)))
(mode_slot WorksWith 1 (+ person))
(mode_slot WorksWith 2 (- person))
(determination positive_example WorksWith)

(modeb MemberOf ((+ person) (# org)))
(mode_slot MemberOf 1 (+ person))
(mode_slot MemberOf 2 (# org))
(determination positive_example MemberOf)

(modeb LivesIn ((+ person) (# location)))
(mode_slot LivesIn 1 (+ person))
(mode_slot LivesIn 2 (# location))
(determination positive_example LivesIn)

(modeb HasSkill ((+ person) (# skill)))
(mode_slot HasSkill 1 (+ person))
(mode_slot HasSkill 2 (# skill))
(determination positive_example HasSkill)

""")
        for org in sorted(orgs):
            f.write(f"(type_constant org {org})\n")
        for loc in sorted(locations):
            f.write(f"(type_constant location {loc})\n")
        for s in sorted(skills):
            f.write(f"(type_constant skill {s})\n")

    # Compute SHA256 checksums
    def get_sha(path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            h.update(f.read())
        return h.hexdigest()

    sha_facts = get_sha(facts_metta_path)
    sha_keys = get_sha(keys_metta_path)
    sha_bias = get_sha(bias_metta_path)

    return {
        "dataset": dataset_name,
        "facts_count": len(fact_list),
        "people_count": len(people),
        "facts_path": facts_metta_path,
        "keys_path": keys_metta_path,
        "bias_path": bias_metta_path,
        "sha_facts": sha_facts,
        "sha_keys": sha_keys,
        "sha_bias": sha_bias
    }

if __name__ == "__main__":
    base_dir = "/home/hope/Projects/warmr-pattern-miner-benchmark/datasets"
    sizes = [
        ("small", 42, 30, 100),
        ("medium", 43, 150, 1000),
        ("large", 44, 400, 5000),
        ("very_large", 45, 800, 10000)
    ]
    manifest = []
    for name, seed, n_people, n_facts in sizes:
        info = generate_kb(seed, n_people, n_facts, os.path.join(base_dir, name), name)
        manifest.append(info)
        print(f"Generated {name}: {info['facts_count']} facts, {info['people_count']} people, sha256={info['sha_facts'][:12]}...")

    import json
    with open(os.path.join(base_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    print("Manifest saved to manifest.json")
