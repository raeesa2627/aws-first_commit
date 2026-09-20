## Project Overview
React is a declarative, component-based JavaScript library for building user interfaces for web and native applications. Maintained by Meta and the open-source community, it enables developers to create reusable UI components that efficiently update when application data changes.

## Tech Stack
* JavaScript / JSX
* TypeScript
* Rust (used in the React Compiler core)
* Node.js & Yarn

## Getting Set Up
*Note: The primary README links to external docs for detailed setup; the following steps represent the standard build workflow for the React monorepo with flagged assumptions.*

1. **Fork and clone the repository:**
   ```bash
   git clone https://github.com/YOUR-USERNAME/react.git
   cd react
   ```
2. **Ensure correct Node.js version:** Make sure Node.js (v18+) is installed. *(Assumption)*
3. **Install dependencies:** Run `yarn install` at the repository root. *(Assumption)*
4. **Build the project:** Run `yarn build` to build React packages locally. *(Assumption)*
5. **Run tests:** Verify your setup by executing the test suite with `yarn test`. *(Assumption)*

## Suggested First Issues

* **#17355 — "Should not already be working" in Firefox after a breakpoint/alert**
  * **Why it's a good starting point:** Explicitly tagged with `good first issue` and involves investigating browser edge-case behavior during state updates.
  * **URL:** https://github.com/react/react/issues/17355

* **#37602 — Bug: DevTools facade returns non-serializable BigInt props and hook values**
  * **Why it's a good starting point:** Has a clearly defined bug scope regarding JSON serialization of `BigInt` values inside the DevTools package.
  * **URL:** https://github.com/react/react/issues/37602

* **#37600 — Bug: Fragment dispatchEvent invokes listeners removed or aborted earlier in the same dispatch**
  * **Why it's a good starting point:** Provides isolated steps to reproduce an event dispatch issue that can be verified and fixed with unit tests in `FragmentInstance`.
  * **URL:** https://github.com/react/react/issues/37600

## Your First PR Checklist
1. **Fork & Branch:** Create a topic branch off `main` (e.g., `git checkout -b fix/devtools-bigint-serialization`).
2. **Code & Test:** Write your fix and add corresponding tests to prevent regressions.
3. **Lint & Format:** Run linter scripts (`yarn lint`) to verify code formatting.
4. **Clear Commit Messages:** Use concise commit messages explaining the context of your fix.
5. **Submit PR:** Push to your fork, open a Pull Request against `react:main`, link the issue number in the PR description (e.g., `Closes #37602`), and complete any CLA requirements if prompted.
