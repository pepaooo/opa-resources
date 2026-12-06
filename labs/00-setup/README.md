# Lab 00: Setup and your first policy

**Goal:** get the `opa` command working and run your first policy.

## Install OPA (pick one)

This repo pins **OPA 1.23.0**. The demo container and CI use the same version.

1. **Homebrew (macOS):**

   ```bash
   brew install opa
   opa version
   ```

2. **Standalone binary.** Use this if Homebrew isn't allowed on a managed laptop; it needs no install:

   ```bash
   curl -L -o opa https://openpolicyagent.org/downloads/v1.23.0/opa_darwin_arm64_static
   chmod +x opa && ./opa version
   ```

   On Intel Macs use `opa_darwin_amd64`. On Linux use `opa_linux_amd64_static`.

3. **Docker only.** Run from the repo root; nothing is installed on the host:

   ```bash
   docker run --rm -v "$PWD":/w -w /w openpolicyagent/opa:1.23.0 test -v labs/00-setup
   ```

## Run it

Evaluate the policy with an input you pipe in:

```bash
echo '{"name": "you"}' | opa eval -d labs/00-setup/hello.rego -I 'data.lab00.hello.greeting'
```

Run its test:

```bash
opa test -v labs/00-setup
```

Run **every** check in the repo (formatting, strict compile, all tests):

```bash
scripts/test.sh
```

## What just happened

- `hello.rego` declares a **package** (`lab00.hello`) and one **rule** (`greeting`).
- `input` is the JSON document a caller sends to OPA. In real systems that's
  the request: who, what, which resource.
- `data.lab00.hello.greeting` is the rule's address. Every rule lives under `data.<package>`.
- `hello_test.rego` is a test: any rule named `test_*` that evaluates to true passes.
  `with input as {...}` replaces the input just for that test.

## Useful tools

- **Rego Playground:** https://play.openpolicyagent.org. Paste a policy and an input and see the result instantly. Great for live tweaks during a talk.
- **VS Code:** the "Open Policy Agent" extension gives syntax highlighting, evaluation and test running.

## Try changing it

Change the greeting to `sprintf("welcome, %s", ...)` and run `opa test -v labs/00-setup`.
The test fails and shows you the actual value. That's the loop for every lab in this repo.
