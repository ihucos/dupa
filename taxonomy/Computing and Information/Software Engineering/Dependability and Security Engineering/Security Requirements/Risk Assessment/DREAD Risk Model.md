# DREAD Risk Model

The DREAD risk model is a qualitative method for rating the severity of a security threat by scoring it on five criteria, whose initials form the acronym: Damage potential, Reproducibility, Exploitability, Affected users, and Discoverability. It became widely known through its use at Microsoft during the company's security push in the early 2000s, and it is one of the most commonly cited threat-ranking schemes in security requirements and threat modelling.

## Context

DREAD emerged alongside structured threat modelling, particularly the practice of enumerating threats to a system and then deciding which deserve attention. In that workflow, analysts first identify threats — often using a scheme such as STRIDE (Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege) — and then need a way to prioritise them. DREAD was intended to supply that ranking step.

It sits in the risk assessment part of security requirements engineering, where the goal is to decide which risks are severe enough to justify design changes, controls, or mitigation effort. It is a qualitative or semi-quantitative tool: rather than estimating monetary loss or annualised frequency, it produces a comparative score that helps teams order threats.

## How the model works

Each threat is rated on five dimensions, typically on a simple scale such as 1 to 3 or 1 to 10. The scores are then combined, most often by summing or averaging them, to give an overall risk value.

- **Damage potential**: how much harm results if the threat is realised. A minor information leak scores low; full compromise of a system or destruction of data scores high.
- **Reproducibility**: how reliably an attack can be repeated. A flaw that works every time scores higher than one that succeeds only intermittently.
- **Exploitability**: how much skill, effort, or access the attack requires. A trivial attack needing only a browser scores high; one requiring specialised knowledge or physical access scores low.
- **Affected users**: how many users or systems are impacted. A defect affecting one account is less severe than one affecting all users.
- **Discoverability**: how easily the vulnerability can be found. A flaw visible in normal use is more dangerous than one buried in obscure conditions.

A concrete example: an unauthenticated attacker who can read any user's private messages through a simple, always-successful web request would score high on all five dimensions and rank as a serious threat. A timing quirk that occasionally leaks a single non-sensitive byte, requiring deep expertise to trigger, would score low across the board.

## Evidence and use

DREAD's main documented use is in Microsoft's threat-modelling guidance from the mid-2000s, where it appears as a suggested prioritisation method. It spread into textbooks, training courses, and tooling, and it remains a recognisable vocabulary for discussing threat severity. Its appeal is practical: it is easy to teach, needs no historical incident data, and forces teams to consider multiple facets of a threat rather than fixating on a single one.

## Criticism and debate

DREAD is widely regarded as useful but flawed, and practitioners disagree about how much weight to give it.

A common criticism is subjectivity. Different analysts assign different scores to the same threat, so results are hard to compare across teams or over time. The five criteria also overlap — damage, affected users, and exploitability are not fully independent — and the arithmetic of summing or averaging them is arbitrary, giving the appearance of precision that the inputs do not support.

Some critics note that Discoverability is the weakest criterion, because a vulnerability's visibility to defenders and to attackers can differ, and because obscurity is not a reliable control. Others argue the model ignores factors such as the value of the asset, the cost of mitigation, and the likelihood of the threat being realised, which more formal risk methods attempt to capture.

Partly for these reasons, Microsoft and others later moved toward approaches based on the affected asset and business impact, and DREAD is now often taught as a starting point or a communication aid rather than a definitive scoring standard. Its lasting contribution is the checklist of questions it embeds: how bad, how repeatable, how easy, how broad, and how findable a threat is.
