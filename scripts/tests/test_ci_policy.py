"""Negative tests for the CI release/version and aggregate-result boundaries."""
import importlib.util
from pathlib import Path
import re
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


version = load('check-ci-version')
gate = load('check-ci-gate')


def parse_dependabot_ignore(block):
    """Parse the deliberately narrow ignore-rule subset and reject drift."""
    rules = {}
    seen_keys = {}
    current = None
    active = None

    def require_nonempty_update_types(number):
        if (current is not None
                and 'update-types' in seen_keys[current]
                and not rules[current]):
            raise ValueError('empty update-types before line %d' % number)

    for number, line in enumerate(block.splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue

        dependency = re.fullmatch(
            r' {6}- dependency-name\s*:\s*(\S+)\s*', line)
        if dependency:
            require_nonempty_update_types(number)
            name = dependency.group(1)
            if name in rules:
                raise ValueError('duplicate dependency-name on line %d' % number)
            rules[name] = []
            seen_keys[name] = {'dependency-name'}
            current = name
            active = None
            continue

        key_value = re.fullmatch(
            r' {8}([A-Za-z][A-Za-z0-9_-]*)\s*:\s*(.*?)\s*', line)
        if key_value:
            if current is None:
                raise ValueError('ignore key before dependency on line %d' % number)
            key, value = key_value.groups()
            if key in seen_keys[current]:
                raise ValueError('duplicate %s key on line %d' % (key, number))
            if key != 'update-types' or value:
                raise ValueError('unsupported ignore key on line %d' % number)
            seen_keys[current].add(key)
            active = key
            continue

        item = re.fullmatch(r' {10}-\s*(\S+)\s*', line)
        if item:
            if current is None or active != 'update-types':
                raise ValueError('orphan ignore value on line %d' % number)
            value = item.group(1)
            if value in rules[current]:
                raise ValueError('duplicate ignore value on line %d' % number)
            rules[current].append(value)
            continue

        raise ValueError('unexpected ignore syntax on line %d' % number)

    require_nonempty_update_types(len(block.splitlines()) + 1)
    return rules


class VersionPolicy(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.poms = ['pom.xml', 'core/pom.xml', 'jsp/pom.xml', 'jakarta/pom.xml',
                     'jakarta-test/pom.xml']
        for name in self.poms:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        self.current = version.ET.parse(self.root / 'pom.xml').findtext('p:version', namespaces=version.NS)
        # Normalize even when these tests run on the intentional release commit.
        self.replace(self.current, '9.8.7-SNAPSHOT')
        self.replace('<tag>v9.8.7-SNAPSHOT</tag>', '<tag>HEAD</tag>')

    def replace(self, old, new, names=None):
        for name in names or self.poms:
            path = self.root / name
            path.write_text(path.read_text().replace(old, new))

    def test_snapshot(self):
        self.assertEqual('snapshot', version.check(self.root, snapshot_only=True))

    def test_retired_esapi_module_is_absent(self):
        root = version.ET.parse(ROOT / 'pom.xml')
        modules = [node.text for node in root.findall('p:modules/p:module', version.NS)]
        self.assertEqual(['core', 'jsp', 'jakarta'], modules)
        self.assertFalse((ROOT / 'esapi' / 'pom.xml').exists())

    def test_accidental_release_rejected(self):
        self.replace('9.8.7-SNAPSHOT', '9.8.7')
        with self.assertRaises(ValueError):
            version.check(self.root)

    def test_reviewed_release_and_next_snapshot(self):
        self.replace('9.8.7-SNAPSHOT', '9.8.7')
        self.replace('<tag>HEAD</tag>', '<tag>v9.8.7</tag>')
        self.assertEqual('release', version.check(self.root))
        self.assertEqual('release', version.check(self.root, ref='refs/tags/v9.8.7'))
        for kwargs in ({'snapshot_only': True}, {'ref': 'refs/tags/v9.8.6'}):
            with self.assertRaises(ValueError):
                version.check(self.root, **kwargs)
        self.replace('9.8.7', '9.8.8-SNAPSHOT')
        self.replace('<tag>v9.8.8-SNAPSHOT</tag>', '<tag>HEAD</tag>')
        self.assertEqual('snapshot', version.check(self.root))

    def test_mismatched_module_or_app(self):
        for name in self.poms[1:]:
            with self.subTest(name=name):
                self.replace('9.8.7-SNAPSHOT', '9.8.6-SNAPSHOT', [name])
                with self.assertRaises(ValueError):
                    version.check(self.root)
                self.replace('9.8.6-SNAPSHOT', '9.8.7-SNAPSHOT', [name])

    def test_snapshot_cannot_claim_release_tag(self):
        with self.assertRaises(ValueError):
            version.check(self.root, ref='refs/tags/v9.8.7')
        self.replace('<tag>HEAD</tag>', '<tag>v9.8.7</tag>')
        with self.assertRaises(ValueError):
            version.check(self.root)


class GatePolicy(unittest.TestCase):
    def test_success(self):
        gate.check({'build': {'result': 'success'}, 'matrix': {'result': 'success'}}, ['build', 'matrix'])

    def test_failure_cancel_skip_and_unknown_fail_closed(self):
        for result in ('failure', 'cancelled', 'skipped', 'neutral', '', None):
            with self.subTest(result=result), self.assertRaises(ValueError):
                gate.check({'build': {'result': 'success'}, 'matrix': {'result': result}}, ['build', 'matrix'])

    def test_missing_or_extra_job(self):
        for needs in ({}, {'build': {'result': 'success'}, 'other': {'result': 'success'}}):
            with self.assertRaises(ValueError):
                gate.check(needs, ['build'])


class DependencySubmissionPolicy(unittest.TestCase):
    def test_dependabot_scans_reactor_once(self):
        dependabot = (ROOT / '.github/dependabot.yml').read_text()
        maven = dependabot.split('- package-ecosystem: maven', 1)[1]
        maven = maven.split('- package-ecosystem:', 1)[0]
        directories = [line.split('- ', 1)[1].strip()
                       for line in maven.splitlines()
                       if line.lstrip().startswith('- /')]

        self.assertEqual(len(directories), len(set(directories)))
        self.assertIn('/', directories)
        self.assertIn('/compatibility/dependencies', directories)

        root = ET.parse(ROOT / 'pom.xml').getroot()
        reactor_modules = {
            '/' + node.text.strip()
            for node in root.findall('.//p:modules/p:module', version.NS)
        }
        self.assertTrue(reactor_modules)
        self.assertEqual(set(), reactor_modules.intersection(directories))

    def test_dependabot_scopes_reviewed_ignores_to_version_updates(self):
        dependabot = (ROOT / '.github/dependabot.yml').read_text()
        maven = dependabot.split('- package-ecosystem: maven', 1)[1]
        maven = maven.split('- package-ecosystem:', 1)[0]
        self.assertIn(
            "maven-security:\n"
            "        applies-to: security-updates\n"
            "        patterns: ['*']",
            maven)

        ignore = maven.split('    ignore:\n', 1)[1]
        rules = parse_dependabot_ignore(ignore)

        minor_and_major = [
            'version-update:semver-minor',
            'version-update:semver-major',
        ]
        expected = {
            'org.apache.felix:org.apache.felix.framework': [],
            'com.puppycrawl.tools:checkstyle': [
                'version-update:semver-major'],
            'org.codehaus.plexus:plexus-utils': [
                'version-update:semver-major'],
            'javax.servlet.jsp:javax.servlet.jsp-api': minor_and_major,
            'javax.servlet:javax.servlet-api': minor_and_major,
            'javax.el:javax.el-api': minor_and_major,
            'jakarta.servlet.jsp:jakarta.servlet.jsp-api': minor_and_major,
            'jakarta.servlet:jakarta.servlet-api': minor_and_major,
            'jakarta.el:jakarta.el-api': minor_and_major,
            'org.apache.httpcomponents.core5:httpcore5': minor_and_major,
            'org.apache.httpcomponents.core5:httpcore5-h2': minor_and_major,
            'org.apache.tomcat.embed:tomcat-embed-jasper': [],
            'org.apache.tomcat:tomcat-annotations-api': [],
        }
        self.assertEqual(expected, rules)
        self.assertEqual(
            {'org.apache.felix:org.apache.felix.framework',
             'org.apache.tomcat.embed:tomcat-embed-jasper',
             'org.apache.tomcat:tomcat-annotations-api'},
            {name for name, update_types in rules.items() if not update_types})

        mutations = {
            'spaced versions key': ignore.replace(
                '        update-types:\n', '        versions : ["[0,)"]\n', 1),
            'duplicate dependency': ignore + (
                '\n      - dependency-name: com.puppycrawl.tools:checkstyle\n'),
            'duplicate key': ignore.replace(
                '        update-types:\n',
                '        update-types:\n        update-types:\n', 1),
            'unknown key': ignore.replace(
                '        update-types:\n', '        directory: /\n', 1),
            'empty update-types': ignore.replace(
                '      - dependency-name: org.apache.felix:org.apache.felix.framework\n',
                '      - dependency-name: org.apache.felix:org.apache.felix.framework\n'
                '        update-types:\n', 1),
        }
        for name, mutation in mutations.items():
            with self.subTest(mutation=name), self.assertRaises(ValueError):
                parse_dependabot_ignore(mutation)

    def test_dependabot_routes_reviewed_coordinates_out_of_broad_group(self):
        dependabot = (ROOT / '.github/dependabot.yml').read_text()
        maven = dependabot.split('- package-ecosystem: maven', 1)[1]
        maven = maven.split('- package-ecosystem:', 1)[0]
        group = maven.split('      maven-dependencies:\n', 1)[1]
        group = group.split('      maven-security:\n', 1)[0]
        block = group.split('        exclude-patterns:\n', 1)[1]
        excluded = [line.split('- ', 1)[1].strip()
                    for line in block.splitlines()
                    if line.startswith('          - ')]
        self.assertEqual(len(excluded), len(set(excluded)))

        # The wrapper's Maven distribution needs individual review; a mixed
        # group PR cannot pass its checks.
        self.assertIn('org.apache.maven:apache-maven', excluded)
        # An HttpClient line change must not fail the broad group either.
        self.assertIn('org.apache.httpcomponents.client5:httpclient5', excluded)

        ignore = parse_dependabot_ignore(maven.split('    ignore:\n', 1)[1])
        versioned = {name for name, update_types in ignore.items() if update_types}
        self.assertEqual(set(), versioned.difference(excluded))
        self.assertNotIn('org.apache.maven:apache-maven', ignore)

    def test_dependabot_scans_each_tomcat_engine_line_separately(self):
        # jsp/ and jakarta/ pin different Tomcat lines under the same
        # coordinates. The reactor scan combines them from the lowest version
        # and writes that line into both modules (#238, #239), so each module
        # needs its own Tomcat-only entry.
        tomcat = {'org.apache.tomcat.embed:tomcat-embed-jasper',
                  'org.apache.tomcat:tomcat-annotations-api'}
        dependabot = (ROOT / '.github/dependabot.yml').read_text()
        entries = dependabot.split('\n  - package-ecosystem: ')[1:]
        maven = [entry for entry in entries if entry.startswith('maven\n')]

        root_ignore = parse_dependabot_ignore(maven[0].split('    ignore:\n', 1)[1])
        self.assertEqual({name: [] for name in tomcat},
                         {name: root_ignore.get(name) for name in tomcat})

        engines = {}
        for entry in maven[1:]:
            directory = re.search(r'^    directory: (\S+)$', entry, re.M)
            self.assertIsNotNone(directory, entry)
            engines[directory.group(1)] = entry
        self.assertEqual(len(maven) - 1, len(engines))

        for directory, entry in engines.items():
            with self.subTest(directory=directory):
                allow = entry.split('    allow:\n', 1)[1].split('    groups:\n', 1)[0]
                allowed = re.findall(r'^      - dependency-name: (\S+)$', allow, re.M)
                self.assertEqual(sorted(tomcat), sorted(allowed))
                self.assertEqual(1, entry.count("        patterns: ['*']"))
                self.assertEqual(
                    {name: ['version-update:semver-major'] for name in tomcat},
                    parse_dependabot_ignore(entry.split('    ignore:\n', 1)[1]))

        expected_lines = {'/jsp': '9.0.', '/jakarta': '10.1.'}
        root = ET.parse(ROOT / 'pom.xml').getroot()
        pinned = {}
        for node in root.findall('.//p:modules/p:module', version.NS):
            module = node.text.strip()
            pom = ET.parse(ROOT / module / 'pom.xml').getroot()
            for dependency in pom.findall('.//p:dependency', version.NS):
                name = '%s:%s' % (
                    dependency.findtext('p:groupId', namespaces=version.NS),
                    dependency.findtext('p:artifactId', namespaces=version.NS))
                declared = dependency.findtext('p:version', namespaces=version.NS)
                if name in tomcat and declared:
                    pinned.setdefault('/' + module, set()).add(declared.strip())

        # A module that pins Tomcat without its own entry would get no updates.
        self.assertEqual(set(expected_lines), set(engines))
        self.assertEqual(set(expected_lines), set(pinned))
        for directory, versions in pinned.items():
            with self.subTest(directory=directory):
                self.assertEqual(1, len(versions), versions)
                self.assertTrue(
                    next(iter(versions)).startswith(expected_lines[directory]),
                    versions)

    def test_plexus_utils_pins_keep_each_plugin_realm_line(self):
        # Dependabot combines every plexus-utils declaration and writes one
        # version into all of them. #274 proposed 3.6.2 -> 3.6.4, moved the
        # 4.0 realms back to 3.6.4 and still passed CI. Each realm keeps the
        # major line its plugin resolves without a pin.
        expected = {
            'pom.xml': {
                'maven-clean-plugin': '4.',
                'maven-resources-plugin': '3.',
                'maven-antrun-plugin': '4.',
                'maven-wrapper-plugin': '4.',
                'build-helper-maven-plugin': '4.',
                'maven-source-plugin': '4.',
                'maven-javadoc-plugin': '4.',
                'jacoco-maven-plugin': '3.',
                'maven-gpg-plugin': '3.',
                'maven-checkstyle-plugin': '4.',
                'central-publishing-maven-plugin': '3.',
            },
            'jakarta-test/pom.xml': {
                'maven-checkstyle-plugin': '4.',
                'maven-clean-plugin': '4.',
                'maven-resources-plugin': '3.',
                'maven-war-plugin': '4.',
                'spring-boot-maven-plugin': '3.',
            },
        }
        all_pins = []
        for name, lines in expected.items():
            pom = ET.parse(ROOT / name).getroot()
            pinned = {}
            for plugin in pom.iter('{%s}plugin' % version.NS['p']):
                for dependency in plugin.findall('p:dependencies/p:dependency',
                                                 version.NS):
                    if dependency.findtext(
                            'p:artifactId', namespaces=version.NS) != 'plexus-utils':
                        continue
                    artifact = plugin.findtext('p:artifactId', namespaces=version.NS)
                    self.assertNotIn(artifact, pinned, name)
                    pinned[artifact] = dependency.findtext(
                        'p:version', namespaces=version.NS)
            self.assertEqual(set(lines), set(pinned), name)
            for artifact, line in lines.items():
                with self.subTest(pom=name, plugin=artifact):
                    self.assertTrue(pinned[artifact].startswith(line),
                                    pinned[artifact])
                    # GHSA-6fmv-xxpf-w3cw affects < 3.6.1 and 4.0.0-4.0.2.
                    floor = (3, 6, 1) if line == '3.' else (4, 0, 3)
                    self.assertGreaterEqual(
                        tuple(int(n) for n in pinned[artifact].split('.')), floor)
            all_pins.extend(pinned.values())
        # Each major line moves as one reviewed version, never piecemeal.
        for line in ('3.', '4.'):
            self.assertEqual(1, len({v for v in all_pins if v.startswith(line)}),
                             sorted(all_pins))

    def test_only_executed_plugins_are_submitted(self):
        workflow = (ROOT / '.github/workflows/dependency-submission.yaml').read_text()
        self.assertIn('-DincludeArtifactIds=', workflow)
        for required in ('exec-maven-plugin', 'maven-help-plugin',
                         'spring-boot-maven-plugin', 'central-publishing-maven-plugin'):
            self.assertIn(required, workflow)
        for inactive in ('maven-release-plugin', 'maven-site-plugin',
                         'flyway-maven-plugin', 'native-maven-plugin'):
            self.assertNotIn(inactive, workflow)

        app_line = next(line.strip() for line in workflow.splitlines()
                        if line.strip().startswith('app_plugins:'))
        for required in ('maven-clean-plugin', 'maven-checkstyle-plugin',
                         'maven-failsafe-plugin', 'maven-war-plugin',
                         'spring-boot-maven-plugin'):
            self.assertIn(required, app_line)
        for inactive in ('maven-source-plugin', 'maven-javadoc-plugin',
                         'maven-help-plugin', 'maven-install-plugin',
                         'build-helper-maven-plugin', 'maven-antrun-plugin'):
            self.assertNotIn(inactive, app_line)
        app_command = '-f jakarta-test/pom.xml'
        self.assertIn(app_command, workflow)
        self.assertLess(workflow.index('Resolve shared library build plugins'),
                        workflow.index(app_command))

    def test_boot_fixture_keeps_no_superseded_overrides(self):
        # Boot 4.1.2's buildpack platform brings the patched Jackson 3.1 line.
        # A stale exact pin here would silently downgrade it, and Enforcer
        # rules do not inspect plugin realms.
        app = ET.parse(ROOT / 'jakarta-test/pom.xml').getroot()
        self.assertIsNone(app.find(
            'p:properties/p:jackson.build.version', version.NS))
        self.assertIsNone(app.find('p:properties/p:tomcat.version', version.NS))
        # Boot 4.2.0 manages OpenTelemetry 1.68.0. The 1.67.0 override that
        # fixed GHSA-ccrj-gw8r-854m under Boot 4.1.2 would now lower it.
        self.assertIsNone(app.find(
            'p:properties/p:opentelemetry.version', version.NS))
        for dep in app.iter('{%s}dependency' % version.NS['p']):
            self.assertNotEqual('tools.jackson.core', dep.findtext(
                'p:groupId', namespaces=version.NS))
        # Selenium 4.54.0 brings Guava 33.8.0 itself; a test-classpath pin
        # would only hide a later Selenium's newer Guava.
        for dep in app.iterfind(
                'p:dependencyManagement/p:dependencies/p:dependency', version.NS):
            self.assertNotEqual('guava', dep.findtext(
                'p:artifactId', namespaces=version.NS))

    def test_selenium_client_matches_browser_image(self):
        app = ET.parse(ROOT / 'jakarta-test/pom.xml').getroot()
        client = app.findtext('p:properties/p:selenium.version', namespaces=version.NS)
        fixture = (ROOT / 'jakarta-test/src/test/java/org/owasp/encoder/testing/'
                   'jakarta_test/BrowserFixture.java').read_text()
        image = re.search(r'selenium/standalone-chrome:([0-9.]+)-\d{8}@sha256:([0-9a-f]{64})',
                          fixture)
        self.assertIsNotNone(image)
        self.assertEqual(client, image.group(1))
        readme = (ROOT / 'jakarta-test/README.md').read_text()
        self.assertIn('`selenium/standalone-chrome:%s-' % client, readme)
        self.assertIn(image.group(2), readme)

    def test_publisher_realm_keeps_httpcore_on_its_httpclient_line(self):
        # No CI job runs the Central publisher, so a green build says nothing
        # about its HTTP stack. #272 proposed HttpCore 5.5 under HttpClient
        # 5.6.5, which was built against HttpCore 5.4. Add a line here only
        # with the HttpCore line that HttpClient release was built against.
        built_against = {'5.7': '5.5'}
        dependabot = (ROOT / '.github/dependabot.yml').read_text()
        match = re.search(r'^      httpcomponents:\n((?: {8}.*\n)+)', dependabot,
                          re.M)
        self.assertIsNotNone(match)
        group = match.group(1)
        self.assertIn('        applies-to: version-updates\n', group)
        self.assertEqual(
            ['org.apache.httpcomponents.client5:httpclient5',
             'org.apache.httpcomponents.core5:httpcore5',
             'org.apache.httpcomponents.core5:httpcore5-h2'],
            [line.split('- ', 1)[1].strip() for line in group.splitlines()
             if line.startswith('          - ')])
        root = ET.parse(ROOT / 'pom.xml').getroot()
        pins = {}
        for plugin in root.iter('{%s}plugin' % version.NS['p']):
            if plugin.findtext('p:artifactId', namespaces=version.NS) \
                    != 'central-publishing-maven-plugin':
                continue
            for dependency in plugin.findall('p:dependencies/p:dependency',
                                             version.NS):
                artifact = dependency.findtext('p:artifactId', namespaces=version.NS)
                if artifact in ('httpclient5', 'httpcore5', 'httpcore5-h2'):
                    self.assertNotIn(artifact, pins)
                    pins[artifact] = dependency.findtext(
                        'p:version', namespaces=version.NS)
        self.assertEqual({'httpclient5', 'httpcore5', 'httpcore5-h2'}, set(pins))
        # Apache omits the patch component for the first release of a line.
        for pin in pins.values():
            self.assertRegex(pin, r'^\d+\.\d+(?:\.\d+)?$')
        client_line = '.'.join(pins['httpclient5'].split('.')[:2])
        core_line = '.'.join(pins['httpcore5'].split('.')[:2])
        self.assertIn(client_line, built_against, pins)
        self.assertEqual(pins['httpcore5'], pins['httpcore5-h2'])
        self.assertEqual(built_against[client_line], core_line, pins)

    def test_consumer_fixture_downloader_uses_submitted_patched_realm(self):
        workflow = (ROOT / '.github/workflows/dependency-submission.yaml').read_text()
        fixture_command = '-f compatibility/dependencies/pom.xml'
        self.assertIn(fixture_command, workflow)
        self.assertLess(workflow.index(fixture_command),
                        workflow.index('Submit build graph'))

        parent = ET.parse(ROOT / 'compatibility/dependencies/pom.xml').getroot()
        plugins = parent.findall('p:build/p:pluginManagement/p:plugins/p:plugin',
                                 version.NS)
        downloader = next(plugin for plugin in plugins
                          if plugin.findtext('p:artifactId', namespaces=version.NS)
                          == 'maven-dependency-plugin')
        self.assertEqual('3.11.0', downloader.findtext('p:version', namespaces=version.NS))
        dependencies = downloader.findall('p:dependencies/p:dependency', version.NS)
        beanutils = next(dependency for dependency in dependencies
                         if dependency.findtext('p:artifactId', namespaces=version.NS)
                         == 'commons-beanutils')
        self.assertEqual('1.11.0', beanutils.findtext('p:version', namespaces=version.NS))

        root = ET.parse(ROOT / 'pom.xml').getroot()
        root_plugins = root.findall('p:build/p:pluginManagement/p:plugins/p:plugin',
                                    version.NS)
        root_downloader = next(plugin for plugin in root_plugins
                               if plugin.findtext('p:artifactId', namespaces=version.NS)
                               == 'maven-dependency-plugin')

        def dependency_coordinates(plugin):
            return sorted(tuple(dependency.findtext('p:' + field,
                                                     namespaces=version.NS)
                                for field in ('groupId', 'artifactId', 'version'))
                          for dependency in plugin.findall(
                              'p:dependencies/p:dependency', version.NS))

        self.assertEqual(root_downloader.findtext('p:version', namespaces=version.NS),
                         downloader.findtext('p:version', namespaces=version.NS))
        self.assertEqual(dependency_coordinates(root_downloader),
                         dependency_coordinates(downloader))

        expected_parent = ('org.owasp.encoder.tests', 'consumer-dependency-parent',
                           '1', 'pom.xml')
        for name in ('jsp.xml', 'jakarta.xml', 'osgi-r6.xml', 'osgi-r8.xml',
                     'legacy-core.xml'):
            child = ET.parse(ROOT / 'compatibility/dependencies' / name).getroot()
            actual_parent = tuple(child.findtext('p:parent/p:' + field,
                                                 namespaces=version.NS)
                                  for field in ('groupId', 'artifactId', 'version',
                                                'relativePath'))
            self.assertEqual(expected_parent, actual_parent, name)
            downloader_overrides = [
                plugin for plugin in child.findall('.//p:plugin', version.NS)
                if plugin.findtext('p:artifactId', namespaces=version.NS)
                == 'maven-dependency-plugin'
            ]
            self.assertEqual([], downloader_overrides, name)

        dependabot = (ROOT / '.github/dependabot.yml').read_text()
        self.assertIn('- /compatibility/dependencies', dependabot)

    def test_api_updates_keep_explicit_compatibility_baselines(self):
        def properties(project):
            return project.find('p:properties', version.NS)

        def dependencies(parent):
            return {
                (dependency.findtext('p:groupId', namespaces=version.NS),
                 dependency.findtext('p:artifactId', namespaces=version.NS)):
                dependency
                for dependency in parent.findall('p:dependencies/p:dependency',
                                                   version.NS)
            }

        def dependency_version(dependency):
            return dependency.findtext('p:version', namespaces=version.NS)

        def dependency_scope(dependency):
            return dependency.findtext('p:scope', namespaces=version.NS)

        def exec_dependencies(project):
            plugins = project.findall('p:build/p:plugins/p:plugin', version.NS)
            plugin = next(item for item in plugins
                          if item.findtext('p:artifactId', namespaces=version.NS)
                          == 'exec-maven-plugin')
            return dependencies(plugin)

        jsp = ET.parse(ROOT / 'jsp/pom.xml').getroot()
        jsp_properties = properties(jsp)
        self.assertEqual('2.3.3', jsp_properties.findtext(
            'p:jsp.api.baseline.version', namespaces=version.NS))
        self.assertEqual('2.3.3', jsp_properties.findtext(
            'p:jsp.api.version', namespaces=version.NS))
        jsp_dependencies = dependencies(jsp)
        jsp_api = jsp_dependencies[('javax.servlet.jsp', 'javax.servlet.jsp-api')]
        self.assertEqual('${jsp.api.version}', dependency_version(jsp_api))
        self.assertEqual('provided', dependency_scope(jsp_api))
        self.assertEqual('${jsp.api.baseline.version}', dependency_version(
            exec_dependencies(jsp)[('javax.servlet.jsp', 'javax.servlet.jsp-api')]))
        self.assertIn('${jsp.api.baseline.version}', jsp_properties.findtext(
            'p:japicmp.old.classpath', namespaces=version.NS))
        self.assertIn('${jsp.api.version}', jsp_properties.findtext(
            'p:japicmp.new.classpath', namespaces=version.NS))
        self.assertNotIn('${jsp.api.version}', jsp_properties.findtext(
            'p:japicmp.old.classpath', namespaces=version.NS))
        self.assertNotIn('${jsp.api.baseline.version}', jsp_properties.findtext(
            'p:japicmp.new.classpath', namespaces=version.NS))

        jakarta = ET.parse(ROOT / 'jakarta/pom.xml').getroot()
        jakarta_properties = properties(jakarta)
        expected = {
            'jakarta.el.api.baseline.version': '6.0.1',
            'jakarta.el.api.version': '6.0.1',
            'jakarta.servlet.api.baseline.version': '6.1.0',
            'jakarta.servlet.api.version': '6.1.0',
        }
        for name, value in expected.items():
            self.assertEqual(value, jakarta_properties.findtext(
                'p:' + name, namespaces=version.NS))

        jakarta_dependencies = dependencies(jakarta)
        jakarta_exec_dependencies = exec_dependencies(jakarta)
        for group, artifact, current, baseline in (
                ('jakarta.el', 'jakarta.el-api',
                 '${jakarta.el.api.version}',
                 '${jakarta.el.api.baseline.version}'),
                ('jakarta.servlet', 'jakarta.servlet-api',
                 '${jakarta.servlet.api.version}',
                 '${jakarta.servlet.api.baseline.version}')):
            coordinate = (group, artifact)
            self.assertEqual(current, dependency_version(
                jakarta_dependencies[coordinate]))
            self.assertEqual('test', dependency_scope(
                jakarta_dependencies[coordinate]))
            self.assertEqual(baseline, dependency_version(
                jakarta_exec_dependencies[coordinate]))

        old_classpath = jakarta_properties.findtext(
            'p:japicmp.old.classpath', namespaces=version.NS)
        new_classpath = jakarta_properties.findtext(
            'p:japicmp.new.classpath', namespaces=version.NS)
        self.assertIn('${jakarta.el.api.baseline.version}', old_classpath)
        self.assertIn('${jakarta.servlet.api.baseline.version}', old_classpath)
        self.assertIn('${jakarta.el.api.version}', new_classpath)
        self.assertIn('${jakarta.servlet.api.version}', new_classpath)
        self.assertNotIn('${jakarta.el.api.version}', old_classpath)
        self.assertNotIn('${jakarta.servlet.api.version}', old_classpath)
        self.assertNotIn('${jakarta.el.api.baseline.version}', new_classpath)
        self.assertNotIn('${jakarta.servlet.api.baseline.version}', new_classpath)

        jsp_fixture = dependencies(ET.parse(
            ROOT / 'compatibility/dependencies/jsp.xml').getroot())
        self.assertEqual('2.2.1', dependency_version(
            jsp_fixture[('javax.servlet.jsp', 'javax.servlet.jsp-api')]))

        jakarta_fixture = dependencies(ET.parse(
            ROOT / 'compatibility/dependencies/jakarta.xml').getroot())
        self.assertEqual('4.0.0', dependency_version(
            jakarta_fixture[('jakarta.el', 'jakarta.el-api')]))
        self.assertEqual('5.0.0', dependency_version(
            jakarta_fixture[('jakarta.servlet', 'jakarta.servlet-api')]))


if __name__ == '__main__':
    unittest.main()
