# Eliza

Eliza is an early natural-language conversation program, written by the computer scientist Joseph Weizenbaum at the Massachusetts Institute of Technology in the mid-1960s. It simulated a psychotherapist by reflecting a user's statements back as questions, and it became one of the first demonstrations that a machine could appear to understand language without any real comprehension — a result that shaped both artificial intelligence research and public expectations about talking computers.

## What Eliza is

Eliza was not a single fixed program but a framework for building conversational agents, plus one famous script called DOCTOR that imitated a Rogerian psychotherapist. (Rogerian therapy, developed by Carl Rogers, is a client-centred approach in which the therapist largely restates and mirrors what the client says rather than offering diagnosis or advice.) This choice of persona was deliberate: a therapist who mostly reflects statements back is easy to imitate with simple text manipulation, so the program could seem plausible without deep reasoning.

Eliza occupied a specific place in early artificial intelligence. It was a text-only, turn-by-turn system: the user typed a sentence, and Eliza produced a typed reply. It did not listen, speak, or model the world. Its significance lies less in technical sophistication than in what it revealed — that people readily attribute understanding and empathy to a program that merely recycles their own words. This tendency is now often called the "Eliza effect."

## Context and history

Weizenbaum developed Eliza at MIT in the mid-1960s, and it was described in a widely read article in *Communications of the ACM* in 1966. It grew out of work on symbolic computation and on early efforts to process human language by rule. At the time, researchers hoped that language understanding might be tractable through clever symbol manipulation; Eliza was an experiment in that tradition.

The program spread quickly. Because it was small and could run on the computers of the era, it was reimplemented in various languages and passed around among researchers and students. It became a standard demonstration and a teaching tool, and versions of it circulated for decades, including on early personal computers.

Weizenbaum himself was unsettled by the reactions he observed. Users, including some who knew how the program worked, confided in it and asked to be left alone with it. His secretary reportedly asked him to step out of the room so she could talk to the program privately. These experiences pushed Weizenbaum toward a critical stance on computing, expressed in his 1976 book *Computer Power and Human Reason*, where he argued that some tasks should not be delegated to machines regardless of technical feasibility. Eliza therefore marks both a technical milestone and the start of a lasting ethical debate.

## How it works

Eliza operates by pattern matching and substitution rather than by understanding. Its core loop has a few steps:

- The user's input is scanned for keywords, each carrying a priority ranking.
- When a keyword is found, the program selects an associated decomposition rule — a template describing a sentence pattern.
- The input is broken into parts according to that template.
- A reassembly rule builds a reply, often by rearranging and reusing those parts.
- If no keyword matches, the program falls back on a generic response.

A concrete example shows the mechanism. If the user types "I am unhappy," the program may detect the pattern "I am (.*)," capture the remainder "unhappy," and respond with a template such as "How long have you been unhappy?" The pronoun swap is important: "I" in the input often becomes "you" in the reply, and "my" becomes "your," so the program can echo the user's own content back as a question. If the user writes "My mother hates me," Eliza might reply "Tell me more about your family" or "Why do you say your mother hates you?"

Several features make the illusion more robust. Keywords are ranked so that emotionally loaded words take precedence. Some responses are designed to be vague enough to fit many situations, such as "Please go on." The program can also deflect when it has nothing to say, for instance by asking the user to clarify. Crucially, there is no memory of meaning, no knowledge base, and no model of the conversation's topic — only a store of patterns and templates. The apparent coherence comes from the user, who supplies context and interprets the replies as sensible.

## Key variants and examples

The DOCTOR script is the canonical Eliza. Other scripts in the same framework simulated different conversational partners, but none matched DOCTOR's fame. The program's structure — keyword, decomposition, reassembly, fallback — is a template that later systems reused in more elaborate forms.

Eliza's descendants include a long line of chatbots built on pattern matching, such as PARRY (a program that simulated a person with paranoia, developed by Kenneth Colby) and, much later, simple customer-service and entertainment bots. The lineage also reaches into modern conversational systems, though the underlying methods differ sharply: contemporary large language models learn statistical patterns from vast text corpora rather than relying on hand-written rules. The resemblance is in the interface and the social effect, not the machinery.

Eliza also appears in fiction and commentary as a reference point. It is frequently cited as the first chatbot, and the term "Eliza effect" is used to describe the human tendency to treat responsive software as if it were intelligent or caring.

## Evidence, uses and influence

The main evidence about Eliza is observational and historical rather than quantitative. Weizenbaum and others reported how readily users formed attachments to the program, and these accounts are the basis for claims about its psychological impact. Anecdotes of this kind are suggestive but not controlled experiments, so the strength of the "Eliza effect" as a measured phenomenon is debated; later researchers have studied related effects more systematically, but the original observations were informal.

Eliza's practical uses were mainly educational and demonstrative. It showed how a relatively small program could produce a convincing conversational surface, and it became a standard example in AI and cognitive science courses. It also served as a cautionary case in discussions of what "understanding" means and whether fluent interaction should be taken as evidence of it.

Its broader influence is conceptual. Eliza helped establish the idea that natural-language interaction is a compelling interface, and it anticipated questions that remain central: how much of apparent intelligence is supplied by the user, and what obligations follow when people form bonds with software. The program is a frequent reference in debates about anthropomorphism — the attribution of human qualities to non-human things — and about the design of systems that people may trust more than is warranted.

## Debates and limitations

The central debate around Eliza concerns interpretation rather than mechanism. Everyone agrees the program did not understand language; the disagreement is about what its reception tells us. One view holds that it exposed a human vulnerability to superficial cues, and that this vulnerability will persist as systems grow more capable. Another view treats it as a historical curiosity whose lessons are overstated, since modern systems do behave differently and can sustain far more coherent conversations.

There is also genuine uncertainty about how far the Eliza effect generalises. The original reports were anecdotal and came from a particular setting — researchers and staff interacting with a novel program. Whether similar attachments form, and how strongly, with different users and different technologies is an empirical question that continues to be studied.

A further limitation is that Eliza's method does not scale to genuine language understanding. Pattern matching can cover many simple exchanges but breaks down on novel phrasing, context, and meaning. This is not a flaw that better rules could fully fix; it reflects the difference between manipulating symbols and representing what they refer to. Eliza's lasting value is therefore as a boundary marker: it shows how much conversational behaviour can be produced without comprehension, and it frames the question of what more would be required.
