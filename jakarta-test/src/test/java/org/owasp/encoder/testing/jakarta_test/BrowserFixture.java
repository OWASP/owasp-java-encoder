package org.owasp.encoder.testing.jakarta_test;

import org.openqa.selenium.chrome.ChromeOptions;
import org.testcontainers.containers.BrowserWebDriverContainer;
import org.testcontainers.utility.DockerImageName;

/** One reviewed image for every required browser test; see README.md. */
final class BrowserFixture {
    private static final String IMAGE = "selenium/standalone-chrome:4.54.0-20261124@sha256:fbce10ba3f369aa6d3c122a4cab9b7e72af2e80ac45f5e6c306f05b2ff83e270";

    static BrowserWebDriverContainer<?> container(ChromeOptions options) {
        return new BrowserWebDriverContainer<>(DockerImageName.parse(IMAGE)
            // Testcontainers 2 parses tag+digest names differently during its compatibility check.
            .asCompatibleSubstituteFor("selenium/standalone-chrome"))
            .withCapabilities(options)
            .withSharedMemorySize(2L * 1024 * 1024 * 1024)
            .withRecordingMode(BrowserWebDriverContainer.VncRecordingMode.SKIP, null);
    }

    private BrowserFixture() { }
}
