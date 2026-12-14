# Maven 3.10.3 wrapper validation — 2026-12-14

The [dependency decision](../.github/DEPENDENCY_DECISIONS.md) covers the
combined updates from #288 through #294. The [Maven release](https://github.com/apache/maven/releases/tag/maven-3.10.3)
includes Resolver 2.0.27 and changes to dependency management for reactor BOMs.
The signing profile requires exactly 3.10.3. Ordinary builds keep their
3.9.16 minimum.

## Distribution

The [Maven Central ZIP](https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/3.10.3/apache-maven-3.10.3-bin.zip)
matched the [Apache SHA-512](https://downloads.apache.org/maven/maven-3/3.10.3/binaries/apache-maven-3.10.3-bin.zip.sha512).
Its SHA-256 matched the wrapper pin
`2de8fb0ea3128cf57d070602a2aa05821647943e1e09bd36f29eb1f7b2bd935d`.
The detached signature verified in an isolated keyring with Apache Maven's
`KEYS` against `88BE34F94BDB2B5357044E2E3A387D43964143E3`, the same key
as 3.10.2. This check alone cannot establish publisher identity.

## Local checks

On macOS with Homebrew OpenJDK 17.0.21.1+0, `scripts/check-wrapper.py`
bootstrapped 3.10.3 with an empty cache and rejected a deliberately incorrect
checksum. Both Wrapper 3.3.4 scripts remain unchanged. Windows bootstrap and
the Docker browser fixture run in CI.

- A clean verify with an empty Maven repository passed 2,302 unit tests,
  seven integration tests, both packaged JSP engines, coverage, API and
  Java 8 signature checks. The existing legacy `jvnet-nexus-releases`
  prefix metadata warning also appeared in the baseline build.
- Maven 3.10.2 and 3.10.3 produced byte-identical effective POMs for the
  updated tree with `performRelease` set to false and again with it set to
  true. Effective SCM metadata matched across all published modules.
- Compared with a separate build of `68ab840` using Maven 3.10.2, all three
  core JARs and both tag libraries' Javadoc JARs were byte-identical. The
  JSP and Jakarta binary and source JARs differed only in the embedded POMs'
  test engine versions. All class files matched.

Release plugin dependencies were resolved locally. Signing, staging and
publication were outside this validation.
