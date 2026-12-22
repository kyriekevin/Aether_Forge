.PHONY: verify install-work install-studio status sync-upstream adapt-upstream

verify:
	python3 -B scripts/validate_repo.py
	python3 -B scripts/adapt_upstreams.py --check
	python3 -B -m unittest discover -s tests -v
	for f in scripts/install.sh scripts/sync-upstream.sh .githooks/pre-commit .githooks/pre-push; do bash -n "$$f" || exit 1; done
	git diff --check
	git diff --cached --check

install-work:
	./scripts/install.sh --profile work

install-studio:
	./scripts/install.sh --profile studio

status:
	./scripts/install.sh --status

sync-upstream:
	./scripts/sync-upstream.sh --all

adapt-upstream:
	python3 -B scripts/adapt_upstreams.py
