# Version Control System

A version control system (VCS) is a software tool that records changes to files over time, allowing specific versions to be recalled, compared, and restored. Within software configuration management, version control is the foundational practice that preserves the history of source code and other artifacts, enables concurrent work by multiple contributors, and supports the identification of exactly which revision produced a given build or release.

## Core Functions

A version control system stores successive revisions of files in a repository. Each change is captured as a revision or commit, typically accompanied by metadata such as the author, timestamp, and a descriptive message. From this history, users can retrieve any prior state, examine the differences between revisions, and trace the origin of individual lines of code. Most systems also support branching, which creates an independent line of development that can later be merged back into the main line. Merging combines changes from divergent branches and, when the same region of a file has been modified in both, requires conflict resolution.

## Repository Models

Two principal models exist. In a centralized version control system, a single server holds the authoritative repository, and clients check out files from it. Subversion and CVS are representative examples. Centralized systems simplify administration and access control but depend on network connectivity and a single point of failure.

In a distributed version control system, each user holds a complete copy of the repository, including its full history. Commits are made locally and exchanged between repositories by pushing and pulling. Git and Mercurial are the most widely used examples. Distributed systems permit offline work, fast local operations, and flexible workflows, at the cost of a steeper conceptual model and larger local storage.

## Key Concepts

Repositories may be classified by how they store data. Delta-based storage records only the differences between successive versions, while snapshot-based storage records the full state of the tracked tree at each commit, relying on content-addressed storage and deduplication to remain efficient. Git, for instance, identifies objects by cryptographic hash, which also provides integrity checking.

A working copy or working tree is the set of files a developer edits. Changes are staged and then committed, producing a new revision. Tags or labels mark significant revisions, such as releases. Ignore rules exclude generated or transient files from tracking.

Branching strategies govern how teams organize parallel work. Common patterns include long-lived main and development branches, short-lived feature branches, and release branches maintained for patching. The choice of strategy interacts with continuous integration and code review practices.

## Role in Software Configuration Management

Version control underpins software configuration management by providing the controlled baseline against which changes are proposed, reviewed, and approved. It supplies the audit trail needed for traceability between requirements, code, and releases, and it enables reproducible builds by pinning dependencies and source to exact revisions. Integration with issue tracking, build servers, and deployment pipelines ties each change to its rationale and its effect.

## Historical Development

Early systems such as SCCS and RCS managed individual files. CVS extended this to multi-file projects and networked collaboration, followed by Subversion's atomic commits. The distributed model, popularized by Git and Mercurial in the mid-2000s, became dominant for open-source and commercial development alike. Modern hosting platforms add pull requests, code review, and continuous integration around the underlying version control system.
