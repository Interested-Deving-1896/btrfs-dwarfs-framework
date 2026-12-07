# BDFS gitlink evidence inspector

Run `python3 scripts/bdfs_version_pin_evidence.py --repo .` inside an existing BDFS checkout to emit `bdfs.gitlink-evidence/v1` JSON. The inspector reads `.gitmodules`, resolves the current `HEAD` revision, and reads recorded mode-160000 entries with `git ls-tree`. It does not run `git submodule`, initialize or update children, fetch remotes, check out revisions, or modify the worktree.

The output distinguishes declared paths with a recorded gitlink (`pinned`), declarations without a gitlink (`missing_gitlink`), and tree gitlinks without a matching declaration (`undeclared_gitlink`). It records the configured URL and parent repository revision, but does not claim that the URL is canonical upstream or that the commit is approved. This is evidence input for FSA; approval and policy remain FSA-owned.

Tests use offline fixtures. No submodule pointer is changed.
