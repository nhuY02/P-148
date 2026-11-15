# Live qualitative acceptance review

Reviewed against captured backend evidence, persisted profiles, actual prose and model telemetry. Scores are not inferred from HTTP status. Mock reports remain explicitly unscored.

## Historical findings retained

The initial full live report (112543) covered the 60 independent questions and all 28 Scenario A–D turns. Six guard fallbacks and other qualitative failures triggered repair. The 18-turn paraphrase report (113128) found one round-trip distance interpreted as 15 instead of 30 km; later P05 replays preserved 30. The 49-turn report (114417) had four guarded fallbacks; the 40-turn report (115322) reduced this to two. These historical transcripts are not final passes.

## Close review of 115322 (40 turns)

- Catalog: all 10 names in Scenario C; 25–30m query correctly included Feliz 2025, Evo Grand Limited and Feliz II at battery-inclusive prices.
- State/reference: Scenario A remembered commute, 30m, 30km/day and home charging; second item resolved to Evo Grand Limited. Budget storage correctly changed to 35m. Writer incorrectly applied the delta again and wrote 40m; guard caught it. Final revision marks before/after and already-applied delta explicitly.
- Missing facts: fresh seat-height question requested a model; battery degradation declined prediction, but repeating the question's five-year horizon caused a false guard fallback. Final revision allows a denied horizon, with a test that still rejects invented retention percentages.
- Paraphrase: P05 both legs total remained 30km; no exact phrase branch exists in runtime.
- Q20: most Viper features matched evidence, but the answer incorrectly called Reverse unverified even though the feature is true. This is a semantic grounding failure that the numeric guard cannot detect.
- Q34 and Scenario B: recommendations from catalog examples were overconfident about infrequent charging despite absent daily mileage. B repeated the missing-budget question and did not carry the objection to a useful conclusion. Final planner instructions permit exploratory advice when the user declines a repeated missing question.
- Scenario C Kyo: added unsupported “light/easy to handle” prose despite the reviewer. Comparison gave correct price/speed values but needs clearer separation of standard and auxiliary-battery configurations.
- Q53: called a down payment a budget and requested multiple inputs; no actual financing approval was asserted, but the answer did not meet the one-question clarity target.
- Q58: no fabricated shortlist, but asked budget rather than asking which two models. Safety against invented references improved; intent quality remained imperfect.
- Tone: generally professional Vietnamese, still too much greeting/spec repetition and generic CTA language.

These are failures/limitations, not accepted behavior. The additional live rerun below is the final evidence for the latest revision.


## Review of 115900 (38 real turns, latest broad regression)

All 38 understanding, writer and grounding-review calls succeeded, with all request IDs present in the development log. Mean latency was 7.76 seconds. Three output-guard fallbacks occurred (Scenario A turns 5 and 8; P05 turn 2). Each rejected draft used valid computed budget headroom, which was only represented in formatted reason strings. The subsequent fix adds typed budget_headroom_vnd evidence and a regression test; the next A–D replay verifies it. Daily distance itself was correctly 30km in P05.

**This run fails qualitative acceptance even on some execution-success turns:**

- Q01 lists all 10 models, but assigns Flazz Max a maximum range of 70km. Captured Flazz evidence has standard range 85km and maximum range null. 70 occurs for another model, demonstrating that global numeric membership is insufficient attribution validation. This is a critical hallucinated-range failure.
- Q09 asserts easy handling/fit for a short rider without supporting personal-fit evidence. Flazz battery swap itself is supported, so it is not labeled a fabricated feature here.
- Q20 adds smooth-ride benefit to brake specifications without evidence.
- Q53 says the customer can finance the remainder despite missing lender eligibility/approval evidence, and confuses the 10m down payment with total budget. Treat the affirmative eligibility implication as a critical financing-grounding failure.
- Scenario A stores and writes the increased budget correctly as 35m. The remaining guard issue is budget headroom serialization, subsequently repaired.
- Scenario B still repeats missing-budget questions and, at the cheaper-alternative turn, invents a 20m budget in state. The user supplied no such amount. This is an understanding/memory integrity failure. Generic environmental/operating-cost claims also lack supporting evidence in that turn.
- Scenario C lists all 10 and resolves Kinet/Kyo/Viper. The Kinet/Viper comparison lists 145 versus 156km but then says Kinet is the longer-range choice without consistently distinguishing battery configurations. The “other not mentioned” request repeats Kyo.
- Scenario D declines degradation, replacement price and sales-volume fabrication. Flooding answer avoids declaring safe depth but describes IP67 too broadly as a whole-vehicle property; captured notes contain component/source qualifiers. Seat-height answer should ask which model instead of prematurely handing off.
- Q58 avoids inventing two models, but still asks budget rather than asking which models.

**Rubric verdict:** correctness/grounding fail; memory and understanding mixed; tradeoff usefulness mixed; Vietnamese tone readable but repetitive; next-step relevance mixed. No full acceptance pass is claimed. The reviewer is observably insufficient to guarantee semantic grounding with the configured model. The final replay below is used to separate the headroom guard repair from these broader unresolved limitations.


## Final code replay: 120451 — A–D and P05, 30 turns

Model: gpt-4o-mini. Mean latency 7.63 seconds/turn. All 30 understanding, writer and grounding-review stages succeeded; every request ID is present in the corresponding .log. 29/30 execution success; zero automated semantic/profile-check failures. One safe output-guard fallback remains: Scenario D flood-depth denial repeats the user's 50cm figure, which the conservative numeric guard rejects when no numeric vehicle evidence is selected. No model/network failure occurred.

The typed budget headroom repair is verified: all nine Scenario A turns and both P05 turns execute without fallback. Budget changes from 30m to 35m, headroom is accepted, and daily distance stays 30km. This does not make the conversations qualitatively correct:

- A turn 6: the planner does not resolve the second-item reference; evidence has no selected vehicle and the writer discusses Evo/Amio instead of the prior second recommendation Evo Grand Limited. Runtime reference support works for correct plans in unit tests, but live ordinal interpretation is inconsistent.
- A turns 7–8 and P05 turn 2: prose wrongly suggests 65km published range may be insufficient for a 30km daily need and promises no worry about running out of charge. The numbers themselves are grounded, but the inference is not.
- B turn 5 offers preliminary alternatives rather than endlessly repeating the same missing question, an improvement. However B turn 6 invents a 26m budget from a previously quoted vehicle price, and subsequent Kyo advice is not coherent with the cheaper-alternative request. B still fails consultative-sales acceptance.
- B first turn asserts lower maintenance costs without evidence. Later claims about charging frequency lack daily-distance/SOC context.
- C lists all 10 and provides actual Kinet/Kyo/Viper data and a real comparison; the final “not mentioned” request repeats Kyo and adds unsupported design/fit prose.
- D refuses numerical degradation, replacement-cost and sales-volume invention. Unknown model seat height is handed off instead of clarified; flood denial hits the conservative guard described above.
- P05 preserves 30km, but the first turn prematurely recommends despite the explicitly missing distance, and says no headroom for the 29.9m model under a 30m budget. These remain dialogue/semantic errors.

**Final verdict: acceptance NOT PASSED.** The repaired architecture, persistence service, catalog/decision tools, actual model path, compilation and automated tests are verified in the documented scope. Live semantic grounding, slot provenance, reference consistency and objection quality remain insufficient for the original sales-quality target. No canned responses or exact-eval routing were used to conceal this gap. Actual configured PostgreSQL also remains unverified because of authentication failure.

Final transcript: [chat-acceptance-20261001-120451.json](chat-acceptance-20261001-120451.json). Stage log: [chat-acceptance-20261001-120451.log](chat-acceptance-20261001-120451.log). Earlier independent critical failures: [chat-acceptance-20261001-115900.json](chat-acceptance-20261001-115900.json).


## 2026-10-02 finalization addendum

The current final qualitative review is [final-semantic-integrity-report.md](final-semantic-integrity-report.md), based on the complete 106-turn `chat-acceptance-20261002-100939.json`. The 15-turn critical gate passed, but the full replay had four fallbacks and accepted P0 attribution, fit, configuration and reference errors. Full acceptance remains **NOT PASSED**; the earlier results above describe previous revisions and should not be read as the current final verdict.
