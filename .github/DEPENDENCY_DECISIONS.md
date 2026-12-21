# Dependency proposal decisions — 1.5.0

Initial review: 2026-09-26. Focused API follow-up: 2026-09-27. Dependabot
proposal-policy follow-up: 2026-09-28. Jackson and proposal-routing follow-up:
2026-10-05. Maven 3.10.0 wrapper follow-up: 2026-10-11. Maven 3.10.1 wrapper
follow-up: 2026-11-16. Maven 3.10.2 wrapper follow-up: 2026-11-23. Build
Helper Plexus Utils pin, Selenium 4.54.0 and Plexus Utils 4.2.0: 2026-11-30.
Maven 3.10.3 and plugin updates: 2026-12-14. Build and publisher updates: 2026-12-21.

PRs [#176](https://github.com/OWASP/owasp-java-encoder/pull/176) and
[#188](https://github.com/OWASP/owasp-java-encoder/pull/188) mixed ordinary build
maintenance with changes to intentional tool/API/engine baselines. These decisions
apply to the reviewed proposals, not to every future version or security advisory.
The [1.x compatibility record](../docs/compatibility-decisions.md) and
[build policy](../BUILDING.md) define the contracts being preserved.

## Accepted build update

Use Maven Bundle Plugin **6.2.0** in place of 6.1.2. Its bnd library moves from
7.3.0 to 7.4.0; the [Felix release notes](https://felix.apache.org/documentation/news.html)
include a fix for dependency resources entering JARs when a module descriptor is
present. This is a packaging tool update, not a reason to change bundle identities,
OSGi import floors, JPMS names, library dependencies or Java 8 runtime support.
Validate generated JAR entries/manifests, original-JAR consumers and deterministic
payloads after the change. Felix's **Maven plugin** is distinct from the deliberately
old **OSGi framework** compatibility fixture.

## Accepted focused API updates

Use `javax.servlet.jsp-api` **2.3.3** as the published `encoder-jsp` provided
dependency. Keep JSP 2.2.1, Servlet 3.0.1 and EL 2.2.5 as the independent minimum
consumer fixture. For the 1.5.0 release, japicmp resolved 1.4.1 against the old support API and the 1.5
artifact against the new one, so inherited API changes are not hidden. The Java 8,
JPMS, OSGi and packaged Jasper checks continue to exercise the original artifacts.
This is a consumer-POM dependency change, not a claim that the minimum supported
JSP container was raised to 2.3.

Use Jakarta Servlet **6.1.0** and Jakarta EL **6.0.1** for the reactor's test
classpath. Their test-scope declarations remain visible in the published source
POM, but Maven does not propagate them into ordinary consumer dependency graphs
and their classes do not enter the adapter JAR. Keep the independent Java 8
packaged-consumer fixture on Jakarta Pages 3.0.0, Servlet 5.0.0 and EL 4.0.0. The
old Servlet 6.0.0 and EL 4.0.0 support JARs were explicit japicmp inputs for the
1.4.1 side of the release comparison; the new side used the new test APIs.

After publication, `1.5.1-SNAPSHOT` compares against the immutable 1.5.0 artifacts.
Its old support classpaths therefore use JSP 2.3.3, Jakarta Servlet 6.1.0 and
EL 6.0.1, matching that release. This does not change the independent minimum
consumer fixtures or the published provided dependencies.

## Post-release Jackson build-plugin fix — 2026-09-28

GitHub's Dependabot alerts for
[GHSA-q4xh-88c3-wmh7](https://github.com/FasterXML/jackson-databind/security/advisories/GHSA-q4xh-88c3-wmh7)
and [GHSA-wjgm-6hv5-3cvf](https://github.com/FasterXML/jackson-databind/security/advisories/GHSA-wjgm-6hv5-3cvf)
surfaced after 1.5.0 publication. Both advisories identify Jackson 3.1.6 as the fixed 3.1 release.
The unpublished Jakarta fixture's executed `spring-boot-maven-plugin:4.1.1`
depends on `spring-boot-buildpack-platform:4.1.1`, which brings in Jackson
databind/core 3.1.5. Pin both to **3.1.6** directly in that plugin's dependencies.
Application dependency management does not control Maven plugin realms.

The resolved fixture compile/runtime/test tree has no Jackson databind; its
existing JSP-only web starter excludes the JSON starter. Jackson annotations
remain test-only via Testcontainers. The core library's independent test-only
Jackson 2.22.3 is outside the two affected 2.x ranges. No application exclusion,
security suppression or published library dependency is added or changed.
Verify both the resolved plugin closure and the packaged browser fixture in CI;
a source-POM pin alone does not demonstrate the executed dependency version.

## Jackson 3.1.7 and proposal routing — 2026-10-05

[GHSA-wv8q-qhhj-9h54](https://github.com/advisories/GHSA-wv8q-qhhj-9h54)
and [GHSA-cxp5-3px4-pw24](https://github.com/advisories/GHSA-cxp5-3px4-pw24)
affect Jackson databind 3.0.0 through 3.1.6 and are fixed in 3.1.7. GitHub
reported both against the Boot plugin-realm pin above. Raise databind and core in
that realm to **3.1.7**. The scope, CI evidence and unchanged library dependencies
from the 2026-09-28 fix still apply. Both advisories also list fixed 2.x releases;
the core library's test-only Jackson 2.22.3 is already the fixed 2.22 release.
This replaces security PR [#231](https://github.com/OWASP/owasp-java-encoder/pull/231),
which failed only on the exact-version policy assertion.

Grouped PR [#232](https://github.com/OWASP/owasp-java-encoder/pull/232) mixed
three different decisions:

- Its Jackson 3.2.3 proposal is not accepted. It moves Boot 4.1.1's plugin realm
  to a minor line that its buildpack platform was not built against, and the
  3.1 line already has the fix. The configuration ignores Jackson minor and major
  version updates; patch and security updates remain eligible.
- Its Maven wrapper 3.10.0 proposal is not rejected, but it is a release-toolchain
  change. The configuration now excludes `org.apache.maven:apache-maven` from the
  broad group so it arrives as its own PR. That PR fails by design until it also
  updates the release enforcer range (`pom.xml`), `scripts/check-wrapper.py`,
  `scripts/check-reproducible.py`, BUILDING.md, README.md and RELEASING.md,
  keeps `mvnw.cmd` LF-normalized in the index (#232 committed CRLF), and records
  reproducibility evidence for the new Maven version.
- Its commons-lang3 3.21.0 build-plugin update is routine and returns in the group.

The Jackson pin remains an exact policy-test value, so every Jackson proposal,
including a security update, needs a matching change to that test and this
record. Excluding Jackson from the broad group keeps such a proposal from blocking
routine updates. Revisit when the Boot parent moves past 4.1.1: if its buildpack
platform brings the same or a newer Jackson, remove the pin, its ignore rules and
the policy assertion together. Enforcer rules do not inspect plugin realms, so a
stale exact pin would silently downgrade Boot's own Jackson.

## Boot 4.1.2 retires the fixture overrides — 2026-10-26

Grouped PR [#257](https://github.com/OWASP/owasp-java-encoder/pull/257) moves the
Jakarta fixture to Spring Boot **4.1.2**. Its `spring-boot-buildpack-platform`
brings Jackson databind/core **3.1.7**, equal to the plugin-realm pin above, so
the pin, its Dependabot ignore and group-exclusion rules, and the exact-version
policy assertion are removed together, as planned. Boot 4.1.2 also manages
Tomcat **11.0.27**, newer than the fixture's 11.0.26 override; keeping that
override failed `RequireUpperBoundDeps`, so it is removed too. A policy test now
fails if either override returns.

PR [#256](https://github.com/OWASP/owasp-java-encoder/pull/256) proposed Jackson
3.1.8 for the pin. No advisory affects 3.1.7, so it is closed in favor of Boot's
managed version; a future Boot patch will carry later Jackson releases.

## Maven 3.10.0 wrapper — 2026-10-11

Accept the Maven **3.10.0** distribution proposed by Dependabot PR
[#235](https://github.com/OWASP/owasp-java-encoder/pull/235). That PR failed only
on the wrapper version assertion and re-committed `mvnw.cmd` with CRLF in the index,
so a separate change completes the checklist above. The wrapper scripts remain
Apache Maven Wrapper 3.3.4 and `mvnw.cmd` is unchanged. The signing profile now
requires exactly 3.10.0. Ordinary builds keep the `[3.9.16,)` minimum.

The ZIP's SHA-256 matches the wrapper properties and the SHA-512 published by
Apache, and its detached signature verifies against a key in Apache Maven's
`KEYS` file. Maven 3.10.0 moves to Resolver 2, breadth-first classpath ordering,
stricter model validation, origin-scoped repository credentials and a Super POM
without plugin management or `release-profile`
([release notes](https://maven.apache.org/docs/3.10.0/release-notes.html)).
This build already declares its plugin versions, `attach-sources`/`attach-javadocs`
executions, encodings and `outputTimestamp`. Effective POMs from 3.9.16 and 3.10.0
differ only in two unused Super POM plugin-management entries (assembly and
release) and, with `performRelease=true`, a redundant `<inherited>true</inherited>`
on the source, Javadoc and deploy plugins. Payload evidence is in the
[Maven 3.10.0 validation](../releases/maven-3.10.0-validation.md).

Credential scoping is the one release-path change this review cannot exercise
without the project's Central token. The first signed `clean deploy` under 3.10.0
should confirm that staging still authenticates before the release relies on it.

## Guava and OpenTelemetry build/test pins — 2026-11-16

[GHSA-xxph-c9ww-hj94](https://github.com/advisories/GHSA-xxph-c9ww-hj94)
affects Guava through 33.7.1 and is fixed in **33.7.2**.
[GHSA-ccrj-gw8r-854m](https://github.com/advisories/GHSA-ccrj-gw8r-854m)
affects OpenTelemetry Java through 1.66.0 and is fixed in **1.67.0**. GitHub
reported both only on build-plugin realms and the unpublished Jakarta fixture's
test classpath. No published library depends on either.

Guava 33.7.2-jre is pinned directly in each executed plugin realm that brought an
affected copy: Checkstyle 12.3.1 (33.5.0) in the root and fixture builds, the
japicmp engine run by `exec-maven-plugin` (33.4.8), `central-publishing-maven-plugin`
(32.1.0, pinned in plugin management so the release profile's existing publisher
mitigations still merge with it), and the fixture's WAR plugin through Guice
(33.4.8). In the fixture, Selenium 4.49.0 brings Guava 33.7.1, so its dependency
management pins 33.7.2-jre, and the `opentelemetry.version` property raises Boot
4.1.2's managed OpenTelemetry BOM from 1.62.0 to 1.67.0 for Selenium's tracing.

Selenium stays on 4.49.0 because the client is aligned with the digest-pinned
browser image. Selenium 4.52.0 already depends on Guava 33.7.2 and OpenTelemetry
1.67.0, so a later reviewed client-and-image update can drop the fixture's
dependency-management pin; drop the OpenTelemetry property once Boot manages
1.67.0 or newer. Remove each plugin-realm Guava pin when that plugin's own graph
reaches 33.7.2. `kotlin-maven-plugin` appears in the fixture's resolved plugin
list with Guava 33.5.0 through Boot's plugin management, but the fixture never
executes it and the dependency submission does not include it.

`./mvnw verify` exercises the new Guava in the Checkstyle and japicmp realms,
and packaging the fixture exercises it in the fixture's Checkstyle and WAR
realms. The publisher realm was resolved, not executed, because there is no
publishing run that skips signing and Central credentials. The next signed
release rehearsal should confirm it before a release relies on it.

## Boot 4.2.0, Guava 33.8.0 and HttpCore — 2026-11-23

Grouped PR [#272](https://github.com/OWASP/owasp-java-encoder/pull/272)
proposed seven updates and passed CI. A separate change takes five of them,
keeps HttpCore and httpcore5-h2 on 5.4.4, and removes the OpenTelemetry
override that #272 left in place.

- Spring Boot **4.2.0** for the Jakarta fixture. It manages OpenTelemetry
  1.68.0, so the fixture's `opentelemetry.version` 1.67.0 override is removed,
  as planned above. #272 kept the override, which would have lowered Boot's
  version. A policy test fails if it returns. Boot 4.2.0 still manages Tomcat
  11.0.27 and now manages Selenium 4.51.0; the fixture stays on 4.49.0 with the
  digest-pinned browser image, so that override is now below Boot's version.
- Guava **33.8.0-jre** in every pin from the 2026-11-16 entry.
  [GHSA-v5x9-67m3-7m56](https://github.com/google/guava/security/advisories/GHSA-v5x9-67m3-7m56)
  (low severity, hash flooding) affects Guava through 33.7.2 and is fixed in
  33.8.0. So far it is published only as a Guava repository advisory, so no
  Dependabot alert reports it. This raises the removal conditions in that
  entry: drop a plugin-realm pin when the plugin's own graph reaches 33.8.0,
  not 33.7.2, and Selenium 4.52.0, which depends on Guava 33.7.2, no longer
  lets the fixture drop its dependency-management pin.
- plexus-archiver **4.16.0**, which upstream describes as binary compatible
  with 4.15.0, Maven Help Plugin **3.6.0**, which now requires Maven 3.9.0 (this
  build requires 3.9.16), and Versions Maven Plugin **2.25.2**.
- HttpCore and httpcore5-h2 stay on **5.4.4**. The publisher realm pins
  HttpClient 5.6.5, which was built against HttpCore 5.4.4; HttpClient 5.7, the
  line built on HttpCore 5.5, is still in beta. Boot 4.2.0's own Maven plugin
  resolves the same 5.6.5 and 5.4.4 pair. No published advisory affects 5.4.4
  (GHSA-hf6x-8p5f-cgmf and GHSA-v3jc-474w-2wm6 were fixed in 5.4.3). No CI job
  runs the publisher, so #272's passing checks did not exercise this pairing.
  The configuration now moves HttpClient and both HttpCore coordinates from the
  broad group into their own `httpcomponents` group, so their patch releases
  arrive together, and ignores HttpCore's minor and major version updates.
  Patch and security updates remain eligible. A policy test keeps the two
  HttpCore pins equal and on the line the HttpClient pin was built against.
  When HttpClient 5.7 is released, its proposal arrives alone in that group
  and fails the test by design. Then move the client and both HttpCore pins
  together, confirm the publisher in a release rehearsal, and update the ignore
  rules and the test with them. An advisory fixed only in HttpCore 5.5 forces
  that review earlier: a security update is not subject to the ignore rules
  and would fail the same test.

## Maven 3.10.1 wrapper — 2026-11-16

Accept the Maven **3.10.1** distribution proposed by Dependabot PR
[#267](https://github.com/OWASP/owasp-java-encoder/pull/267). As with #235, that
PR failed only on the wrapper version assertion and re-committed `mvnw.cmd` with
CRLF in the index, so a separate change completes the checklist above. The
wrapper scripts remain Apache Maven Wrapper 3.3.4 and `mvnw.cmd` is unchanged.
The signing profile now requires exactly 3.10.1. Ordinary builds keep the
`[3.9.16,)` minimum.

3.10.1 is a bugfix release for 3.10.0 with Resolver 2.0.25 and no listed
security fixes ([release notes](https://maven.apache.org/docs/3.10.1/release-notes.html)).
The ZIP's SHA-256 and SHA-512 match, and its signature verifies against Apache
Maven's `KEYS`. Effective POMs from 3.10.0 and 3.10.1 are identical, and JARs
and module POMs built by each are byte-identical. The 1.6.0 publication already
exercised 3.10.0's credential scoping against Central. The reference-JDK
reproducibility script still needs to run before the next release; see the
[Maven 3.10.1 validation](../releases/maven-3.10.1-validation.md).

## Maven 3.10.2 wrapper — 2026-11-23

Accept the Maven **3.10.2** distribution proposed by Dependabot PR
[#273](https://github.com/OWASP/owasp-java-encoder/pull/273). Like #235 and
#267, that PR failed only on the wrapper version assertion and re-committed
`mvnw.cmd` with CRLF in the index, so a separate change completes the checklist
above. The wrapper scripts remain Apache Maven Wrapper 3.3.4 and `mvnw.cmd` is
unchanged. The signing profile now requires exactly 3.10.2. Ordinary builds keep
the `[3.9.16,)` minimum.

3.10.2 is a bugfix release for 3.10.1 with Resolver 2.0.26 and no listed
security fixes ([release notes](https://maven.apache.org/docs/3.10.2/release-notes.html)).
Apart from Maven's own modules and Resolver, the only bundled library that
changes is Plexus Utils, from 3.6.2 to 3.6.4. The ZIP's SHA-256 and SHA-512
match, and its signature verifies against Apache Maven's `KEYS`. Effective POMs
from 3.10.1 and 3.10.2 are identical, and JARs and module POMs built by each are
byte-identical. The signing profile and the reference-JDK reproducibility script
have not run under 3.10.2 and need to before the next release; see the
[Maven 3.10.2 validation](../releases/maven-3.10.2-validation.md).

## Build Helper 3.9.0 and Plexus Utils 4.0.2 — 2026-11-30

PR [#283](https://github.com/OWASP/owasp-java-encoder/pull/283) moved Build
Helper from 3.8.0 to 3.9.0. 3.8.0 declared Plexus Utils 4.1.0 directly; 3.9.0
no longer uses it and declares no version, so its realm resolves **4.0.2**
through `file-management` 3.2.0.
[GHSA-6fmv-xxpf-w3cw](https://github.com/advisories/GHSA-6fmv-xxpf-w3cw)
(directory traversal in `extractFile`) affects 4.0.0 through 4.0.2 and is fixed
in 4.0.3, the reason for the existing 4.0.3 pins. #283 described the realm as
moving to 4.2.0; that was wrong. Build Helper's `add-resource` goal does not
call `extractFile`, but the realm is executed and submitted to the dependency
graph, which listed 4.0.2 after the merge.

Pin Plexus Utils **4.0.3** in the Build Helper realm. The Maven Wrapper Plugin
3.3.4 realm also resolves 4.0.2. It runs only when the wrapper is regenerated
and is not submitted, but it gets the same pin. Both join the 4.x lines in the
policy test. Remove either pin when its plugin resolves 4.0.3 or newer without
it. A plugin update can lower a transitive as well as raise it, so compare the
resolved plugin closure before and after, not only the declared versions.

## Selenium 4.54.0 retires the fixture's Guava pin — 2026-11-30

Move the Jakarta fixture's Selenium client from 4.49.0 to **4.54.0** and its
browser image from `selenium/standalone-chrome:4.49.0-20260909` to
`4.54.0-20261124` together, as the fixture README requires. The new image is
Chrome and ChromeDriver 158 on Ubuntu 26.04; its index digest
`fbce10ba…e270` equals the SHA-256 of the registry's index response and lists
linux/amd64 and linux/arm64. Boot 4.2.0 manages Selenium 4.51.0, so the 4.49.0
override had been holding the fixture below Boot's own version; the override
stays, now above it, to keep the client on the image's release.

Selenium 4.54.0 depends on Guava 33.8.0 and OpenTelemetry 1.68.0. With the
fixture's Guava dependency-management pin removed, its test tree resolves
Guava 33.8.0-jre and OpenTelemetry 1.68.0, so the pin from the 2026-11-16 and
2026-11-23 entries is removed, as those entries planned. The WAR plugin realm's
Guava pin is unrelated and stays. A policy test keeps the client version equal
to the image tag and fails if a Guava pin returns to the fixture's dependency
management. The browser test needs Docker and runs in CI, not locally.

## Plexus Utils 4.2.0 in the 4.x realms — 2026-11-30

Move all ten 4.x plugin-realm pins from 4.0.3 to **4.2.0**: Clean, Antrun,
Source, Javadoc, Checkstyle, Maven Wrapper and Build Helper in the root build,
and Checkstyle, Clean and WAR in the Jakarta fixture. The six 3.6 realms stay
on 3.6.4, because their plugins resolve the 3.x line without a pin.

Security review:

- **Advisories.** No GitHub or OSV advisory affects 4.2.0. The only advisory
  touching 4.x, GHSA-6fmv-xxpf-w3cw, is fixed in 4.0.3. plexus-xml is an
  optional dependency of 4.2.0, so the pin adds no plexus-xml to any realm.
- **Provenance.** The JAR the build resolved has SHA-256
  `67a4240e08284c7514bf1e34de349125dfce7a3d1f51aaab32010d5b61df5068`. It and
  the POM verify against key `32118CF76C9EC5D918E54967CA80D1F0EB6CA4BA`
  (Sylwester Lachiewicz), which is in Apache Maven's `KEYS` file and whose
  signatures on the Plexus Utils 3.6.4 and plexus-archiver 4.16.0 JARs this
  build already pins also verify. 4.0.3 was signed by Guillaume Nodet's key, also a Maven committer's.
- **Behavior.** 4.2.0 stops `FileUtils.forceDeleteOnExit` and
  `deleteDirectory` from following symbolic links out of the tree being deleted,
  the same fix 3.6.3 gave the 3.x realms. 4.1.0 stopped `DirectoryScanner`
  from excluding `.gitignore` and `.cvsignore` by default; this repository's
  only such files are at the root and in `compatibility/`, outside every
  packaged source, resource and webapp tree. `translateCommandline` now splits
  at tabs and line breaks outside quotes; the antrun JSP engine passes each
  argument as a single `<arg value>`, and no configured argument contains one.
- **Evidence.** Built JARs, including source and Javadoc JARs, are
  byte-identical to main. The fixture WAR's 193 entries match main's by name,
  size and CRC except its own embedded `pom.xml`. With and without the signing
  profile, and for the fixture's executed plugins, no realm resolves a Plexus
  Utils version in an advisory range. The Maven Wrapper Plugin realm, which the
  normal build never runs, was executed in a scratch copy with `wrapper:wrapper`:
  it loaded 4.2.0 and regenerated `mvnw` and `mvnw.cmd` byte for byte.

The policy test now also fails if any pin falls into an advisory range
(below 3.6.1 on 3.x, below 4.0.3 on 4.x) or if the realms on one major line
disagree, so a partial or downgrading proposal fails CI. The semver-major
ignore rule, counted from the 3.6 floor, still suppresses routine 4.x
proposals; security updates remain eligible. Move the 4.x realms together by
hand after the same review.

## Maven, plugin dependencies and JSP engines — 2026-12-14

- Use Maven **3.10.3** for the wrapper and signing profile (#292). Keep both
  wrapper scripts unchanged. The proposed Windows script diff only changed
  line endings, which `.gitattributes` already sets on checkout. See the
  [distribution and build checks](../releases/maven-3.10.3-validation.md).
- Apply #293 to the six Plexus Utils **3.x** declarations only. The
  [3.7.0 release](https://github.com/codehaus-plexus/plexus-utils/releases/tag/plexus-utils-3.7.0)
  includes XML reader and serializer fixes. The existing policy test caught
  the proposed downgrade of all ten 4.2.0 declarations. Keep those on 4.2.0.
- Update Surefire and Failsafe together to **3.7.0**, Versions to **2.26.0**
  and plexus-archiver to **4.16.1** (#290). The Plexus Utils and Archiver JAR
  signatures verify against the same key from Maven's `KEYS` used above,
  `32118CF76C9EC5D918E54967CA80D1F0EB6CA4BA`.
- Use HttpClient **5.6.6** in the Central publisher (#291). Its
  [parent POM](https://repo.maven.apache.org/maven2/org/apache/httpcomponents/client5/httpclient5-parent/5.6.6/httpclient5-parent-5.6.6.pom)
  specifies HttpCore **5.4.4**. Resolving the release plugins confirmed that
  version for both httpcore5 and httpcore5-h2 and Plexus Utils 3.7.0 in
  both the GPG and Central plugins.
- Keep Jasper and annotations paired at **9.0.125** for the javax engine
  (#288) and **10.1.63** for the Jakarta engine (#294). Both engines run
  only in integration tests. Published library dependencies are unchanged.

## Build and test dependencies — 2026-12-21

[PR #299](https://github.com/OWASP/owasp-java-encoder/pull/299) updates
japicmp to **1.0.0** and Animal Sniffer to **1.30.0**. Remove the Guava
override from the Exec plugin. Maven resolved Guava **33.8.0-jre** through
japicmp itself, meeting the November removal condition.
In separate copies of the built JARs, renaming `Encode.forHtml` in core and
`EncodingTag.setValue` in each adapter caused the API check to reject all
three changes against 1.6.0.

Jackson **2.23.1** applies to core tests and the Central publisher. Spring
Boot **4.2.1** brings Tomcat **11.0.30** to the unpublished Jakarta fixture.
Published library dependencies are unchanged.

## Publisher HTTP stack — 2026-12-21

Dependabot [#300](https://github.com/OWASP/owasp-java-encoder/pull/300)
updates HttpClient alone. Its [5.7 parent POM](https://repo.maven.apache.org/maven2/org/apache/httpcomponents/client5/httpclient5-parent/5.7/httpclient5-parent-5.7.pom)
imports the HttpCore 5.5.1 BOM. Move both `httpcore5` and `httpcore5-h2`
to **5.5.1** with HttpClient **5.7** in the Central publisher. Keep patch
updates grouped and review future line changes together. The policy check
accepts a two-part release such as 5.7 and still requires identical Core pins.

The 0.12.0 publisher built an unsigned POM-only bundle locally with these
versions and Jackson 2.23.1.
The fixture used `skipUpload=true` and `ignorePublishedComponents=false`.
A second fixture sent the bundle and queried its status on a loopback test
server with dummy credentials. This exercised the HTTP client without
contacting Central. Before releasing with this stack, confirm signing and
Central validation in a release rehearsal and drop the staged deployment.

## Deferred proposals and reconsideration conditions

| Proposal | Disposition and required evidence before reconsideration |
| --- | --- |
| Checkstyle 12.3.1 → 14.1.0 | Keep 12.3.1 for the JDK 17 build. PR #188 fails with Java 21 classfile version 65 on Java 17. Reconsider with a separately reviewed build/release-JDK migration and source-policy validation; this is not a claim that the old engine has upstream support. |
| Plexus Utils 3.6.2 → 4.1.0 in GPG/Central plugin dependencies | Keep the reviewed 3.x mitigation, at 3.7.0 since 2026-12-14. The [upstream 4.x migration](https://github.com/codehaus-plexus/plexus-utils) moves XML utilities to a separate artifact; 4.1 also changes DirectoryScanner default exclusions. A newer major is not a drop-in plugin-realm security fix. Reconsider with actual plugin linkage, isolated signing/bundle/rehearsal evidence, transitive-advisory review and repeatable payloads. |
| javax Servlet 3.0.1 → 4.0.1; EL 2.2.5 → 3.0.0 | Keep the test-only minimum API fixtures. These are not bundled production container implementations. Modern engine coverage is separate; replacing the minimum tests would remove evidence for existing consumers. |
| Jakarta Pages 3.0.0 → 4.0.0 | Keep the published provided Pages 3 API and existing `[3.0,4)` package ranges. Reconsider only with a reviewed minimum-runtime/API migration, public POM implications and compatibility evidence. |
| Jasper/annotations 9.0.122 or 10.1.60 → 11.0.26 in the isolated tag fixtures | Keep coherent Tomcat 9 (`javax`) and 10.1 (`jakarta`) engines. PR #188 fails the javax engine with missing `javax.servlet.jsp.tagext.SimpleTagSupport` after the Tomcat 11 switch. The optional Boot/browser WAR already exercises Tomcat 11. Patch updates within each engine line come from the separate `/jsp` and `/jakarta` Dependabot entries described below. Cross-line migration needs a separate coverage decision. |

A dependency's test/build scope does not dismiss an advisory. Check each finding's
actual affected versions, executed path and proposed remedy; use a supported fix
or document a specific mitigation/decision. Security alerts remain visible. These
proposals do not authorize raising a library or release baseline, and a future
security fix may require revisiting a decision above.

## Older PR #176

Its GPG 3.2.8, Central 0.11.0, versions-maven-plugin 2.22.0, Boot 4.1.1 and
optional-app API modernization were already delivered by #180/#185; #187 supplied
the reviewed publisher-plugin mitigations. Site is deliberately disabled with an
explicit lifecycle version. Doxia/Reflow and dormant project-info/FindBugs/PMD/JXR
report tooling were retired in #185, so their old update proposals are obsolete.
The versions plugin pin remains; only its old reporting execution was retired. The remaining Felix change is
accepted above, and the library API proposals have explicit dispositions above.
Close #176 as superseded, without restoring removed tooling or bypassing its
failed tests. Replace #188's mixed group with the focused accepted change and this
record; a grouped PR closure is not proof that every proposed upgrade was applied.

## Future Dependabot proposals

The [configuration](dependabot.yml) excludes thirteen coordinates from the broad
Maven **version-update group**: the nine baseline-sensitive coordinates above,
the publisher realm's HttpClient and two HttpCore coordinates, which share the
`httpcomponents` group, and the Maven distribution used by the wrapper. For the
eight of those coordinates with a rejected proposal in #218–#227 and the two
HttpCore coordinates from #272, it also ignores only the SemVer minor or major
version-update classes covered by the decisions above. The Maven wrapper and
HttpClient have no ignore rule. The two Tomcat engine coordinates, the other
rejected proposals in that range, have their own entries described below.
This prevents the weekly job from recreating proposals that merely replace
historical comparators, minimum-consumer fixtures, coherent servlet-engine
lines, or reviewed tool majors. The accepted Felix Maven Bundle Plugin remains
individually updateable.

Apart from the Felix framework fixture and the root entry's two Tomcat rules,
every rule uses `update-types`, not a version range or an unqualified coordinate
ignore. GitHub documents that `update-types` affects version updates,
not security updates, so the Maven security-update group and security alerts
remain eligible:
<https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference#update-types-ignore>.
Future minor or major upgrades covered by these rules require a deliberate
compatibility change and manual proposal; remove or narrow the matching rule as
part of that reviewed change. Ordinary Maven changes continue separately.

Dependabot combines repeated Maven coordinates and classifies an update from the
lowest version it found. Consequently, when one coordinate has both a historical
input and a newer current input, a current-line patch may be classified as a
minor or major change from the old floor and suppressed from routine version
PRs. This affects, for example, the split JSP/Jakarta API comparators and the
mixed Plexus Utils plugin realms. It is an explicit noise-versus-automation
tradeoff: manually review those coordinates during dependency and release
maintenance, and always when an advisory appears. The behavior is pinned in
Dependabot's [`DependencySet`](https://github.com/dependabot/dependabot-core/blob/a6e095f540c6542facc06ba47f66418da50d669c/common/lib/dependabot/file_parsers/base/dependency_set.rb#L158-L170)
and [`IgnoreCondition`](https://github.com/dependabot/dependabot-core/blob/a6e095f540c6542facc06ba47f66418da50d669c/common/lib/dependabot/config/ignore_condition.rb#L50-L65)
implementations.

For the Tomcat JSP engine fixtures, that combination writes a wrong version
instead of suppressing one. `jsp/` pins Jasper and the annotations API on Tomcat
9.0 (`javax`) and `jakarta/` pins the same coordinates on 10.1 (`jakarta`). The
reactor scan combined them from 9.0 and wrote 9.0.123 into both modules in #238
and #239, which broke the Jakarta engine; #241 applied each line's patch instead.
The root entry therefore ignores both coordinates outright, so its combined scan
cannot propose a cross-line version or security update. Separate `/jsp` and
`/jakarta` entries allow only those two coordinates. A module scan fetches the
module and its parent POM but not sibling modules (Dependabot's Maven
[`FileFetcher`](https://github.com/dependabot/dependabot-core/blob/fed09ef6f7252c3d527cf592f871a6b83fdeea17/maven/lib/dependabot/maven/file_fetcher.rb#L42-L48)),
so each sees one engine line and proposes its patch release as one grouped pull
request. These entries ignore only major version updates, which would replace
the engine, so security updates remain eligible there. A policy test requires
every reactor module that pins these coordinates to have its own entry on its
expected line.

Plexus Utils has the same problem without that remedy. Ten plugin realms pin
4.2.0 and six pin 3.7.0, each on the major line its plugin resolves without a
pin. Dependabot PR
[#274](https://github.com/OWASP/owasp-java-encoder/pull/274) proposed 3.6.2 →
3.6.4, wrote 3.6.4 into all fourteen declarations and passed CI, although that
moves the 4.0.3 realms back to the 3.x line. A separate change applied 3.6.4 to
the six 3.6 realms only: Resources, JaCoCo, GPG and the Central publisher in
the root build, and Resources and the Boot plugin in the Jakarta fixture. 3.6.3
and 3.6.4 are bugfix releases with no advisory. They stop `FileUtils` deletes
from following symbolic links, split `translateCommandline` input at tabs and
line breaks, and fix an `MXParser` crash. Both lines live in the same POMs, so
per-directory entries cannot separate them. A policy test records each realm's
major line instead, so a combined proposal that crosses lines fails CI and is
replaced by hand.

The 4.0.3 realms were not changed then. Plexus Utils 4.2.0 carries the same fixes as
3.6.3, but the semver-major ignore rule, counted from the 3.6 floor, suppresses
4.x proposals, and 4.1 changed `DirectoryScanner`'s default exclusions (see the
table above). That separate review moved them to 4.2.0 on 2026-11-30; see the
entry above.

The root directory monitors the complete Maven reactor once; listing each reactor
module again produced duplicate pull requests. The Tomcat-only `/jsp` and
`/jakarta` entries do not duplicate it because the root entry ignores everything
they allow. The standalone `compatibility/dependencies` Maven project remains a
separate monitored directory.
No security-alert dismissals or automatic merges are introduced. The pre-existing
unqualified Felix framework fixture exception remains scoped and documented in
[CI/security operations](CI_SECURITY.md); it and the root entry's two Tomcat
rules are the only ignore rules without an explicit version-update class.

When a new security proposal or manually raised compatibility change revisits a
deferred baseline, compare it with this dated record and current upstream evidence.
Do not automatically close a security proposal or infer permanent rejection from
an older version decision.
