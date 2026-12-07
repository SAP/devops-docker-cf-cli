# CF download integrity

The CF CLI and plugins are downloaded from exact GitHub releases. Their SHA-256
values are committed here, not fetched from the publication endpoint at build
time. The CLI archive is verified before extraction; all three plugin binaries
are verified before any plugin is installed or executed. HTTP failures and
checksum mismatches abort the build. Only HTTPS downloads and redirects are allowed.

## Pinned artifacts

| Artifact | Version | Release asset |
| --- | --- | --- |
| CF CLI | 8.19.0 | [cf8-cli_8.19.0_linux_x86-64.tgz](https://github.com/cloudfoundry/cli/releases/download/v8.19.0/cf8-cli_8.19.0_linux_x86-64.tgz) |
| Multiapps | 3.11.1 | [multiapps-plugin.linux64](https://github.com/cloudfoundry/multiapps-cli-plugin/releases/download/v3.11.1/multiapps-plugin.linux64) |
| Create-Service-Push | 1.3.2 | [CreateServicePushPlugin.linux64](https://github.com/dawu415/CF-CLI-Create-Service-Push-Plugin/releases/download/1.3.2/CreateServicePushPlugin.linux64) |
| HTML5 | 1.4.9 | [cf-html5-apps-repo-cli-plugin-linux-amd64](https://github.com/SAP/cf-html5-apps-repo-cli-plugin/releases/download/v1.4.9/cf-html5-apps-repo-cli-plugin-linux-amd64) |

The CLI, Multiapps, and HTML5 hashes were computed from the downloads and matched
against GitHub's release-asset SHA-256 digests. Create-Service-Push has no published
SHA-256; its local SHA-256 was computed from the release binary, whose SHA-1 also
matched the CF-Community catalog (`61b1e9b1a8f5b0fcbbc82e69fb0fd1659c9f5d86`).
This records the accepted bytes; it is not a source-code security audit.

Create-Service-Push remains sourced from a personal account for compatibility.
A compromised publisher cannot replace the pinned bytes without a checksum
change in this repository. Maintainers should separately evaluate replacing it
or moving the accepted artifact to an organization-controlled mirror.

## Updating a dependency

1. Review the exact upstream release and its provenance. Prefer an
   organization-controlled source or approved mirror.
2. Download the exact asset over HTTPS. Compute its SHA-256 locally and compare
   it with a trusted publisher checksum or signature where available. Do not
   blindly accept a new checksum after a failed build.
3. Update the Dockerfile version/URL and the appropriate checksum together in a
   reviewed PR. Build arguments can change URLs or versions, but cannot bypass
   the repository-local digest checks.
4. Run `python3 -m unittest discover -s tests -v`, build the AMD64 image, and check
   `cf --version`, `btp --version`, and `cf plugins`.

These pins cover the CF CLI and the three plugins only. The BTP installer, base
image, and operating-system packages are outside this change's scope.
