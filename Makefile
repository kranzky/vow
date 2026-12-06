# Building Vow.
#
#   make            build build/vowc from the C seed (needs only a C compiler)
#   make test       run the test suite with the compiler and, for programs in the
#                   v0.3 language, the frozen Rust bootstrap compiler; the
#                   reference-counting checks (debug runtime) and the differential
#                   verifier check
#                   (after an edit to the compiler, std/ or the runtime it asks
#                   for make bootstrap first: the tests run the seed's compiler)
#   make bootstrap  rebuild the compiler with itself (starting from the seed), check
#                   the self-hosting fixpoint (stage 2 and stage 3 emit identical C)
#                   and refresh the seed
#
# The Rust bootstrap compiler (bootstrap/) is frozen at the v0.3 language. Programs
# that use later features say so in a "// language: 0.4" line, and only the
# self-hosted compiler runs them.
#   make site       build vowsite (tools/vowsite) and generate public/ from site/
#
# Verification needs Z3 on the PATH (or VOW_Z3=/path/to/z3).
#
# vowc keeps the proofs it has made in a store shared by every program (~/.cache/vow).
# Here it keeps them in build/cache instead, unless VOW_CACHE is already set.

CC ?= cc
CFLAGS ?= -O2 -std=c11 -w
RUST_VOWC = bootstrap/target/release/vowc
export VOW_CACHE ?= $(CURDIR)/build/cache
# The standard library modules (std/<name>.vow), each embedded in the compiler as
# compiler/std_<name>.vow (see std_source in compiler/load.vow).
STD = text json list math path flags time random csv sets fs lines

# A recipe that fails does not leave its target behind, half written and newer than
# its sources (an empty compiler/runtime_h.vow, when Z3 is missing).
.DELETE_ON_ERROR:

all: build/vowc

build/vowc: seed/vowc.c runtime/vow_rt.h
	@mkdir -p build
	$(CC) $(CFLAGS) -I runtime -o $@ seed/vowc.c

$(RUST_VOWC): $(wildcard bootstrap/src/*.rs) runtime/vow_rt.h
	cd bootstrap && cargo build --release -q

test: build/vowc $(RUST_VOWC) test-current test-site test-rc differential test-fingerprint test-lsp
	@echo "== bootstrap compiler (Rust, frozen at the v0.3 language)"
	@VOW_FROZEN=1 VOWC=$(CURDIR)/$(RUST_VOWC) tests/run.sh
	@echo "== self-hosted compiler"
	@VOWC=$(CURDIR)/build/vowc tests/run.sh

# vowc uses the copies of std/ and of the runtime that are built into it, and
# build/vowc comes from the seed: after an edit to any of them, or to the compiler,
# the tests would run what was there before. So they first check that the embedded
# copies are their sources embedded, and that the seed is what the compiler's source
# gives. make bootstrap brings both up to date.
test-current: build/vowc
	@echo "== the embedded files and the seed are current"
	@build/vowc run tools/embed.vow -- runtime/vow_rt.h runtime_header | cmp -s - compiler/runtime_h.vow || { echo "compiler/runtime_h.vow is not runtime/vow_rt.h embedded: run make bootstrap"; exit 1; }
	@for m in $(STD); do \
	  build/vowc run tools/embed.vow -- std/$$m.vow std_$$m | cmp -s - compiler/std_$$m.vow || { echo "compiler/std_$$m.vow is not std/$$m.vow embedded: run make bootstrap"; exit 1; }; \
	done
	@build/vowc emit-c compiler/vowc.vow --no-line-directives | cmp -s - seed/vowc.c || { echo "seed/vowc.c is not what compiler/*.vow gives: run make bootstrap"; exit 1; }

build/vowsite: tools/vowsite/vowsite.vow build/vowc runtime/vow_rt.h
	build/vowc build tools/vowsite/vowsite.vow -o $@

site: build/vowsite
	@mkdir -p public/md
	./build/vowsite
	cp README.md ROADMAP.md docs/*.md public/md/
	cp site/llms.txt site/CNAME install.sh public/

test-site: build/vowsite
	@echo "== vowsite"
	@VOWSITE=$(CURDIR)/build/vowsite tools/vowsite/tests/run.sh

bootstrap: build/vowc compiler/runtime_h.vow $(STD:%=compiler/std_%.vow)
	@mkdir -p build
	@echo "== stage 1: the seed compiler verifies and builds the current source"
	build/vowc build compiler/vowc.vow -o build/stage1 --no-cache
	@echo "== stage 2: stage 1 verifies and builds itself"
	build/stage1 build compiler/vowc.vow -o build/stage2 --no-cache
	@echo "== fixpoint: stage 2 and stage 3 must emit identical C"
	build/stage1 emit-c compiler/vowc.vow --no-line-directives > build/stage2.c
	build/stage2 emit-c compiler/vowc.vow --no-line-directives > build/stage3.c
	cmp build/stage2.c build/stage3.c
	cp build/stage3.c seed/vowc.c
	# A fresh file: overwriting a binary in place can get it killed by macOS code signing.
	rm -f build/vowc && cp build/stage2 build/vowc
	@echo "fixpoint reached; seed/vowc.c updated"

# build/vowc is needed to make them but does not make them out of date (hence the |).
compiler/runtime_h.vow: runtime/vow_rt.h tools/embed.vow | build/vowc
	build/vowc run tools/embed.vow -- runtime/vow_rt.h runtime_header > $@

compiler/std_%.vow: std/%.vow tools/embed.vow | build/vowc
	build/vowc run tools/embed.vow -- $< std_$* > $@

clean:
	rm -rf build bootstrap/target

test-rc: build/vowc
	@echo "== reference counting (debug runtime)"
	@VOWC=$(CURDIR)/build/vowc tests/rc.sh
	@echo "== the same with --check-contracts: every contract also checked at runtime"
	@RC_FLAGS=--check-contracts VOWC=$(CURDIR)/build/vowc tests/rc.sh

# The language server (tools/lsp), and its session test.
lsp: build/vow-lsp

build/vow-lsp: tools/lsp/vowlsp.vow compiler/*.vow std/*.vow build/vowc
	build/vowc build tools/lsp/vowlsp.vow -o $@

test-lsp: build/vow-lsp
	@echo "== language server"
	@build/vowc test tests/lsp/lsp_test.vow

# The verifier version must change whenever the SMT it emits does (tests/fingerprint.sh).
test-fingerprint: build/vowc
	@echo "== verifier version and SMT fingerprint"
	@VOWC=$(CURDIR)/build/vowc tests/fingerprint.sh

fingerprint: build/vowc
	@VOWC=$(CURDIR)/build/vowc tests/fingerprint.sh --update

differential: build/vowc $(RUST_VOWC)
	@echo "== differential: both verifiers"
	@RUST_VOWC=$(RUST_VOWC) VOWC=build/vowc tests/differential.sh

.PHONY: all test bootstrap clean site test-site test-rc differential test-fingerprint fingerprint lsp test-lsp fuzz fuzz-compiler fuzz-gen

# Soundness fuzzing: mutants of the verified test programs that still verify must pass
# every runtime contract check (tests/fuzz.py). Not part of `make test`: it takes a while.
fuzz: build/vowc
	python3 tests/fuzz.py --count $(or $(COUNT),500) --seed $(or $(SEED),1)

# The same, mutating the compiler's own source (slower: each mutant is a compiler build).
fuzz-compiler: build/vowc
	python3 tests/fuzz.py --target compiler --count $(or $(COUNT),100) --seed $(or $(SEED),1)

# Randomly generated programs, with every contract the verifier proves checked at runtime
# (tests/genfuzz.py).
fuzz-gen: build/vowc
	python3 tests/genfuzz.py --count $(or $(COUNT),1000) --seed $(or $(SEED),1)
