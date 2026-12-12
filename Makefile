.PHONY: verify install-work install-studio status sync-upstream

verify:
	python3 -B scripts/validate_repo.py
	python3 -B -m unittest discover -s tests -v
	bash -n scripts/install.sh scripts/sync-upstream.sh .githooks/pre-commit .githooks/pre-push
	git diff --check

install-work:
	./scripts/install.sh --profile work

install-studio:
	./scripts/install.sh --profile studio

status:
	./scripts/install.sh --status

sync-upstream:
	./scripts/sync-upstream.sh
