# Code Review Practices

Code review is the systematic examination of source code by people other than its author before the code is accepted into a shared codebase. It is one of the most widely used quality practices in software engineering, valued both for catching defects early and for spreading knowledge across a team.

## Context and Purpose

Code review sits alongside other verification techniques such as automated testing, static analysis, and pair programming. Its distinctive feature is human judgement: reviewers can assess design, readability, naming, security assumptions, and maintainability in ways that automated tools handle poorly. Reviews also serve a social function, distributing familiarity with different parts of a system and reducing dependence on any single developer.

The practice has roots in older formal inspection methods, in which teams examined design documents and code against checklists in scheduled meetings. Modern code review is generally lighter, asynchronous, and tool-mediated, having grown alongside distributed version control systems and web-based hosting platforms where changes are proposed, discussed, and merged.

## How Reviews Are Conducted

Most teams use a *pull request* or *merge request*: the author proposes a set of changes on a branch, and reviewers comment before the changes are merged into the main line of development. The workflow typically includes:

- **Preparation.** The author keeps changes small and coherent, writes a description of intent, and may run tests and linters first.
- **Inspection.** One or more reviewers read the diff (the list of added and removed lines), ask questions, and flag problems.
- **Discussion.** Comments range from blocking concerns to optional suggestions; authors respond, revise, or explain.
- **Approval and merge.** Once concerns are resolved and required approvals are given, the change is integrated.

Tooling matters. Platforms such as GitHub, GitLab, Gerrit, and Phabricator provide line-level commenting, review history, and automated checks. Some organisations require a fixed number of approvals; others rely on ownership rules, where designated maintainers must sign off on changes to particular files.

## Evidence and Variation

Research on industrial code review, much of it observational rather than experimental, suggests that reviews are more effective at finding maintainability and design issues than at catching deep logic defects, which testing and analysis often find more cheaply. Review effectiveness depends heavily on change size: large changes receive shallower scrutiny, and reviewers commonly report that many small changes are easier to assess than a few enormous ones. This has led to a widespread guideline that changes should be kept small, though what counts as "small" varies by team and language.

Practices differ across contexts. In open-source projects, review is often public and asynchronous, with maintainers acting as gatekeepers. In regulated industries, review may be documented for compliance and tied to formal sign-off. Some teams use checklists; others prefer free-form discussion. There is no single standard, and adoption ranges from mandatory multi-reviewer approval to informal, occasional inspection.

## Debates and Limitations

Several tensions recur. Review adds latency to development, and reviewers' time is expensive, so teams weigh thoroughness against speed. Excessive nitpicking over style can demoralise authors, which is one reason many projects automate formatting and linting so humans can focus on substance. There is also disagreement about anonymity, with some arguing that named reviewers are more accountable and others that anonymous review reduces bias. Questions of tone and inclusion matter: harsh or dismissive comments can deter contributors, particularly newcomers.

Automated review tools, including static analyzers and increasingly machine-learning-based assistants, now handle routine checks and can suggest changes. Whether these tools substitute for human review or merely shift its focus is unsettled; most practitioners treat them as complements rather than replacements, since they cannot fully assess intent, design trade-offs, or context.

## Significance

Code review remains a central practice because it couples defect detection with collective ownership of code. It shapes not only what ships but also how teams communicate, how standards are transmitted to less experienced developers, and how technical decisions are recorded and justified. Its effectiveness, however, is contingent on how it is implemented: small changes, clear intent, respectful discussion, and automation of trivial checks tend to make review valuable, while large unreviewed changes or adversarial cultures undermine it.
