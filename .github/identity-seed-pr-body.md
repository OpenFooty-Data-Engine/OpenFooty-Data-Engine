## Scope
Stage the retained 29 November OpenFootball team rows as source-seeded, unreviewed registry candidates.

## Included
- One opaque UUIDv4 canonical ID per exact retained source row, generated once and persisted in the seed map.
- Candidate-only source crosswalks scoped to the observed competition and season.
- Candidate-only competition memberships derived from fixture participation.
- Creation events and exact source evidence references.
- Empty alias collection; no cross-provider identity decisions.

## Safety
- Preserves all schema-v6 IDs and fixture references.
- Does not infer country codes, association, gender, age group, or team scope.
- Does not approve links, aliases, or memberships.
- Does not call providers or write to production databases.
- The seed map is the durable allocation authority; reruns must reuse it.
- Full JSON Schema and relational validation plus focused tests run before PR creation.
