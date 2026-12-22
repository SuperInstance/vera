.PHONY: test rust-test python-test field-test demo examples scenarios fmt lint

test: rust-test python-test

rust-test:
	cargo test --workspace

python-test:
	PYTHONPATH=policy_lab/src python3 -m unittest discover -s policy_lab/tests -v
	python3 -m unittest discover -s field_lab/tests -v

field-test:
	python3 -m unittest discover -s field_lab/tests -v

demo:
	cargo run -p vera-cli -- demo

scenarios:
	cargo run -p vera-cli -- scenarios

examples:
	bash examples/run_all.sh

fmt:
	cargo fmt --all -- --check

lint:
	cargo clippy --workspace --all-targets -- -D warnings
