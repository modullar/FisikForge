# Design Memory, by LoopForgeLab

## 1. The problem (a hypothesis)
Cost-saving changes get proposed again on a sibling part after they were rejected.
The reason sits in a change-request note or a supplier email.
This comes from customer interviews; time saved is not measured.

## 2. The idea
Keep why changes were accepted or rejected in Cognee memory.
Before proposing, the agent recalls it and judges every candidate change.
Blocked changes never reach the proposal, and each verdict cites its source.

## 3. Demo: BR-207
Without memory: thinner sheet, 18% (toy), already rejected on BR-114.
With memory: bent flange plus punching, 15% (toy).
One engineer note on BR-207 blocks the material change on BR-310.

## 4. How it works
Cognee graph with an ontology, one recall per part, one verdict call.
A reviewer agent writes supplier-limit checks into the same memory.
CLI, Streamlit page with the memory graph, GitHub issue as the change request.

## 5. Honest limits and next step
Toy costs, part descriptions instead of CAD, a few documents of sample data.
The eval covers one part and cannot separate the two query strategies.
Next: a real change log, more parts in the eval, real cost estimates.
