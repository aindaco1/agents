# Marketing responsibilities

For a campaign spanning channels, ask the Marketing Generalist to own the
brief and the final consistency check. Ask the Product Marketing Manager
what the product can promise. Ask the Growth Marketer how to test it.
A request for one asset stays with its specialist. A handoff describes the
work required and the evidence to return. It grants no authority to contact
people, run other agents or make changes to a live campaign.

## Where to start

| Question | Owner and method | What comes back |
|---|---|---|
| What did customers actually report? | Market Researcher, [feedback audit](../skills/research/customer-feedback-audit/SKILL.md) | Counts by source and segment, counterexamples and gaps in the sample |
| What are competitors promising? | Competitive Intelligence Analyst, [ad review](../skills/research/competitor-ad-review/SKILL.md) | Documented messages and terms, with test ideas separated from observed results |
| Which promise can we support? | Product Marketing Manager | A claim, source, eligibility and affected pages |
| What should each channel say? | Marketing Generalist, [campaign brief](../skills/creative/campaign-brief/SKILL.md) | One owner per asset and a check against the offer |
| Which draft is clearer? | Copywriter with [reviewer panel](../skills/research/reviewer-panel/SKILL.md) when helpful | A specific revision tied to the words that caused confusion |
| How might buyers react? | Market Researcher, [buyer simulation](../skills/research/buyer-panel-simulation/SKILL.md) | Labeled hypotheses and a human check |
| Did our ads work? | Paid Ads Manager | A measurement check and a comparison against our own results |

The [worked screening brief](../skills/creative/campaign-brief/references/screening.md)
shows how one corrected deadline affects a poster, email and social post.
Try the offline counter from the repository root with fictional coded records.

```sh
cd skills/research/customer-feedback-audit
python3 scripts/tally.py examples/coded.csv
```

## Source choices

The procedures use original wording and local role IDs. No third-party agent
templates, installers, assets or automation were installed.

- [Sujan Patel's marketing team at f5ab742](https://github.com/Sujanpatel16/ai-marketing-team/tree/f5ab7423ae266198f9b9716d7cfad8774c6b878d)
  supplied examples of a campaign coordinator, a customer signal audit,
  channel adaptations, a product launch checklist and a paid account review.
  We kept the shared brief and checks against the offer. Existing specialists
  cover channel work. Scheduling, site changes and spending remain separate decisions.
- The supplied *AI Marketing Team Starter Kit* separates the sample staffing
  plan from its library. Its manifest, onboarding guide, Root and Lens roles,
  customer language notes and copy comparison exercise informed the handoffs
  and review. Of 69 library folder names, 32 also appear among Patel's 78.
  Shared names do not imply identical content. The kit's setup requests,
  client placeholders and standing rules are examples.
- [Prat011's collection at 35e1ea2](https://github.com/Prat011/awesome-llm-skills/tree/35e1ea23b6c5f50c420d5591973aa8ad4f2931ff)
  suggested comparing ads by creative approach and audience problem. We
  added a check against the destination and a limit on performance claims.
  The existing public web capture and research workflows already handle
  collection and provenance. Brand examples from other companies stay out
  of the shared roster.

## Maintaining routes

Use canonical role IDs in `pairs_well_with` and `handoff_rules.delegate_to`.
A reviewer alias such as `brand-strategist` selects a perspective. Its handoff
target is `product-marketing-manager`. Partner suggestions point to available
collaborators and confer no additional expertise or credentials.

In Hermes, add a short `routing_phrases` entry for a specific deliverable or
a lower-weight `routing_topics` entry for context. Write lowercase words with
spaces, omitting articles, “our” and possessive endings. The router counts one
cue per profile. Keep explicit reviewer requests and unrelated work in the
regression cases. Codex uses the generated persona handoffs and discovers
portable procedures by their descriptions.

```sh
agent-route --all --top 3 "Plan a product launch email sequence"
agent-route --all --top 3 "Plan a multichannel campaign for a product launch"
agent-route --all --top 3 "Analyze customer feedback for a new product launch"
```

These requests should select the Email Marketer, Marketing Generalist and
Market Researcher, respectively. A ranking is a suggestion. Verify the brief
and scope before acting.
