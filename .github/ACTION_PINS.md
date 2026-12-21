# Reviewed action pins

Resolved release tags through each authoritative repository Git ref (including
annotated-tag dereferencing) on 2026-10-18 UTC; Setup Java and CodeQL were
updated and rechecked on 2026-11-10 UTC, both again on 2026-11-23 UTC, and
CodeQL again on 2026-11-30, 2026-12-14 and 2026-12-21 UTC.
These are source pins, not claims that runtime tool downloads are made immutable
by pinning an action.

| Repository/action | Release | Commit |
| --- | --- | --- |
| `actions/checkout` | [v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1) | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| `actions/setup-java` | [v6.3.0](https://github.com/actions/setup-java/releases/tag/v6.3.0) | `d1374f8ac74474200d16ef8ecee22c7ae7a51880` |
| `actions/upload-artifact` | [v7.0.2](https://github.com/actions/upload-artifact/releases/tag/v7.0.2) | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |
| `actions/download-artifact` | [v8.0.2](https://github.com/actions/download-artifact/releases/tag/v8.0.2) | `9000827ccba6bdab643e8b6fd33ac0654aef8333` |
| `github/codeql-action` | [v4.39.7](https://github.com/github/codeql-action/releases/tag/v4.39.7) | `536ab0cf61cdc964bbc218ac93b5274e7c297b2c` |
| `advanced-security/maven-dependency-submission-action` | [v6.0.1](https://github.com/advanced-security/maven-dependency-submission-action/releases/tag/v6.0.1) | `a64327a7329c9939cf675e458452febe1894a70c` |

CodeQL uses the `init` and `analyze` subactions at the same commit. No other
external actions or reusable workflows are referenced. Upload/download were
originally reviewed together for PR #175 and advanced with CodeQL in
[PR #240](https://github.com/OWASP/owasp-java-encoder/pull/240). The current
release-to-commit mappings were rechecked on the dates above; this inventory refresh
does not claim a new full source audit. The two artifact-action release tags resolve
directly to the commits above. All actions are JavaScript actions, not composite
actions with hidden
`uses` references. Their metadata, entrypoints and relevant credential/download
paths were reviewed, along with the release changes.

CodeQL's release tag is annotated: the Git ref points to tag object
`faf3e3d1797bc5b1e86869552ce4a683cbc8d678`, which must be dereferenced to the
commit in the table. Do not copy an annotated tag object's SHA into a commit
pin. Verify the object's type and follow tag targets until it is a commit
(equivalently, inspect the peeled `refs/tags/<version>^{}` Git ref).

- Checkout uses Git and the supplied token for retrieval; persistence is disabled.
- Setup Java runs its bundled JavaScript, downloads Temurin from the upstream
  service when absent from the hosted toolcache and verifies the distribution.
  Dependency caching is disabled. JDK version lines are intentionally updated
  within their supported major versions; a commit pin does not pin the JDK bytes.
  The v6.1.0 source review covered Temurin version parsing, download verification,
  GPG-agent cleanup, Maven settings generation and dependency updates. Its new
  credential-origin and plugin-repository inputs are unused here. The changed
  Central exclusion behavior requires repository inputs that these workflows
  do not set. v6.2.0 adds an `mvn-mirrors` input that only writes a
  `<mirrors>` section to the generated settings when set; these workflows do
  not set it. Its other changes are Liberica and Corretto version resolution,
  which this project does not use, and bundled dependency updates (Undici 6.29.1).
  v6.3.0 makes the Java problem matcher opt-in. These workflows do not set
  `problem-matcher`, so compiler diagnostics and uncaught exceptions no longer
  become annotations; they stay in the build logs, and failures still fail the
  step. It also rejects `architecture` values that are not a single plain token
  (unset here), adds Microsoft OpenJDK 25.0.5.0.2 and fixes JetBrains Runtime
  hotfix version selection, neither of which this project uses, and updates
  fast-xml-parser to 5.12.0. Its release tag points directly to the commit above.
- Artifact actions use bundled clients and GitHub's artifact service. Both run on
  Node.js 24 and require a runner supporting that runtime (2.327.1+); this project
  uses current GitHub-hosted runners, including in Java 8 jobs. The action runtime
  does not change the library JVM baseline. Upload 7 defaults to ZIP archives;
  the packaged-consumer upload explicitly retains `archive: true`. The optional
  direct single-file upload mode is not used. Download 8 extracts those archives
  with `skip-decompress: false` and explicitly fails a digest mismatch with
  `digest-mismatch: error`, replacing the old warning behavior. The only download
  names `packaged-consumers` from the same workflow run; no cross-repository/run
  token or privileged cross-run reuse is configured. Source, action metadata,
  packaged client dependency changes and release notes were reviewed together.
  The full PR runtime matrix verifies the resulting directory layout against
  original-JAR classpath/JPMS/OSGi consumers before merge.
- CodeQL runs bundled JavaScript and obtains its corresponding CodeQL tools/query
  bundle. No repository token with content-write permission or custom scanner
  secret is available to the analysis jobs.
  The v4.39.0 source review covered tool retrieval, checkout validation, caching
  and status reporting. Its minimum CodeQL bundle is 2.20.7; these workflows use
  the action's newer default bundle. Init and analyze both use the workspace-root
  checkout, satisfying the new checkout-path validation. Default Setup's proxy
  changes do not enable Default Setup or a private registry in this repository.
  v4.39.2 moves the default bundle to CodeQL 2.27.4, warns on bundles 2.22.3 and
  earlier (not used here), warns about traced analysis on macOS/Xcode 27 (these
  jobs run on Ubuntu) and removes the undocumented TRAP-cache cleanup variable,
  which these workflows never set. v4.39.3 fixes diff-informed alert filtering
  for paths with spaces or non-ASCII characters. v4.39.4 moves the default
  bundle to CodeQL 2.27.5. Its other changes are a duration in the toolcache
  cleanup log and telemetry, a feature-flag refactor that keeps the same flags,
  and bundled dependency updates (fast-xml-parser 5.12.1, follow-redirects
  1.16.3, node-forge 1.4.3). v4.39.5 moves the default bundle to CodeQL
  2.27.6, renames "improved incremental analysis" to "overlay analysis" in
  its messages and input descriptions, and updates the bundled minimatch to
  11.0.8 and archiver's readdir-glob to v4. Its other changes are in the
  action's own CI. v4.39.6 reports cancelled jobs separately in the init
  post step and updates dependencies including node-forge 1.4.4.
  v4.39.7 updates the default CodeQL bundle to 2.27.7 and addresses
  [GHSA-r4rr-x8p7-qv2x](https://github.com/github/codeql-action/security/advisories/GHSA-r4rr-x8p7-qv2x).
  Our workflow uses the default bundle. It supplies neither registry credentials
  nor an external repository token to `init`.
- Maven submission v6.0.1 runs the checkout's Maven command with the pinned
  `com.github.ferstl:depgraph-maven-plugin:4.0.3`, then submits with GitHub's bundled
  dependency toolkit. It has no composite action references. Its source logs
  the snapshot. Maven plugins and their resolved transitives remain a separate
  supply-chain boundary, covered by build graph submission.

Working allowlist (GitHub-owned/verified blanket allowances are disabled):

```text
actions/checkout@*
actions/setup-java@*
actions/upload-artifact@*
actions/download-artifact@*
github/codeql-action/init@*
github/codeql-action/analyze@*
advanced-security/maven-dependency-submission-action@*
```

GitHub's full-SHA policy separately enforces the immutable action reference.
Dependabot proposes SHA updates weekly; reviewers must repeat source/release and
transitive behavior review, run actionlint, and wait for the full packaging gates.
Future release actions in #95 must satisfy the same inventory and review policy.
