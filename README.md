# Public organisation profile

The rendered profile is [profile/README.md](profile/README.md). Edit its text outside the INDEX markers; the generator replaces only the section between them.

- Refreshes hourly at minute 17 UTC and on manual workflow dispatch.
- Repository topics: `ai`, `homelab`, `security`, `gaming`, `website`, `tools`, `finance`. Unknown topics fall back to Uncategorised.
- Five recently pushed active projects, separate archive, profile repositories and disabled projects excluded.
- Offline tests: `python3 scripts/generate.py --self-test`.
- API errors preserve the existing index; changes only are committed.

## Public metadata only

The generator calls the public GitHub API without an authentication token and separately checks public visibility. No private credentials or private repository metadata belong in this repository.
