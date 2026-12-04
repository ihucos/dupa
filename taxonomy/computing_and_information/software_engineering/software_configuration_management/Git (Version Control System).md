# Git (Version Control System)

Git is a distributed version control system designed to track changes in source code during software development. Created by Linus Torvalds in 2005 for the development of the Linux kernel, it has become the most widely used version control system in software engineering. Git is free and open-source software, distributed under the terms of the GNU General Public License version 2.

## Architecture

Git is a distributed system, meaning that every developer's working copy of a repository is a complete repository with full history. Unlike centralized systems such as Subversion or CVS, Git does not rely on a single central server for most operations. Cloning, committing, branching, merging, and inspecting history all occur locally, and network access is required only for synchronizing changes with other repositories.

Git stores data as a directed acyclic graph of snapshots. Each commit records a complete snapshot of the project tree at a point in time, together with metadata such as the author, timestamp, and a message. Commits reference their parent commits, forming a chain of history. Content is addressed by cryptographic hashes, typically SHA-1, which ensures data integrity: any alteration of stored content changes its identifier.

Git's design emphasizes immutable objects and cheap branching. Branches are simply movable pointers to commits, so creating and switching branches is nearly instantaneous and requires little storage. This model encourages workflows based on short-lived feature branches that are merged back into a mainline.

## Core Concepts

The working directory, the staging area (also called the index), and the repository form the three main states of a Git project. Files in the working directory are modified by the developer; changes are added to the staging area with the `git add` command; and staged changes are recorded permanently in the repository with `git commit`.

A repository can have multiple remotes, which are named references to other copies of the project, usually hosted on a server. The `git push` and `git pull` commands transfer commits between a local repository and a remote. Merging integrates divergent lines of development. When changes conflict, Git marks the conflicting regions and requires manual resolution before the merge can complete. Rebasing is an alternative that reapplies commits onto a new base, producing a linear history.

## History and Adoption

Before Git, the Linux kernel project used the proprietary BitKeeper system. When the free-of-charge license was withdrawn in 2005, Torvalds wrote the first version of Git in a matter of weeks. Its performance, distributed nature, and robust branching model drove rapid adoption.

Git is now the de facto standard for version control in both open-source and commercial software development. Hosting platforms such as GitHub, GitLab, and Bitbucket provide remote repositories, code review, and continuous integration services built around Git. The system is also used outside software development for tracking changes to documents, configuration files, and other text-based artifacts.

## Impact on Software Configuration Management

Within software configuration management, Git changed practices around branching, release management, and collaboration. Its lightweight branching enabled workflows such as topic branches, pull requests, and distributed code review, which replaced older models of locking files or committing directly to a shared trunk. Tools for continuous integration and deployment commonly trigger builds from Git events, making the repository the central source of truth for a project's build and release pipeline.
