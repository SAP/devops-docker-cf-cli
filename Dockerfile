FROM buildpack-deps:bookworm-curl

LABEL org.opencontainers.image.source=https://github.com/SAP/devops-docker-cf-cli
LABEL org.opencontainers.image.description="An image for the cf cli"
LABEL org.opencontainers.image.licenses=Apache-2.0

ENV VERSION=0.1

# https://github.com/hadolint/hadolint/wiki/DL4006
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# ps needs to be available to be able to be used in docker.inside, see https://issues.jenkins-ci.org/browse/JENKINS-40101
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      jq \
      procps && \
    rm -rf /var/lib/apt/lists/*

# add group & user
ARG USER_HOME=/home/piper
RUN addgroup -gid 1000 piper && \
    useradd piper --uid 1000 --gid 1000 --shell /bin/bash --home-dir "${USER_HOME}" --create-home

ARG INSTALL_DIR=/usr/local/bin
ARG CF_CLI_VERSION=8.19.0
COPY checksums/cf-cli.sha256 /tmp/cf-cli.sha256
WORKDIR /tmp
RUN curl --fail --show-error --silent --location --proto '=https' --proto-redir '=https' \
      "https://github.com/cloudfoundry/cli/releases/download/v${CF_CLI_VERSION}/cf8-cli_${CF_CLI_VERSION}_linux_x86-64.tgz" -o /tmp/cf-cli.tgz && \
    sha256sum --check --strict cf-cli.sha256 && \
    tar -xzf /tmp/cf-cli.tgz -C "${INSTALL_DIR}" && \
    rm /tmp/cf-cli.tgz /tmp/cf-cli.sha256 && \
    cf --version

RUN curl https://cli.btp.cloud.sap/btpcli-install.sh | bash -s -- -o "${INSTALL_DIR}" -v latest && \
    btp --version

RUN install -d -o piper -g piper /tmp/cf-plugins
COPY checksums/plugins.sha256 /tmp/cf-plugins/sha256sums

USER piper
WORKDIR ${USER_HOME}

# Set user agent header suffix for multiapps CLI plugin
ENV MULTIAPPS_USER_AGENT_SUFFIX="ppiper/cf-cli"
ARG MTA_PLUGIN_VERSION=3.11.1
ARG MTA_PLUGIN_URL=https://github.com/cloudfoundry/multiapps-cli-plugin/releases/download/v${MTA_PLUGIN_VERSION}/multiapps-plugin.linux64
ENV MULTIAPPS_DISABLE_UPLOAD_PROGRESS_BAR=true
ARG CSPUSH_PLUGIN_VERSION=1.3.2
ARG CSPUSH_PLUGIN_URL=https://github.com/dawu415/CF-CLI-Create-Service-Push-Plugin/releases/download/${CSPUSH_PLUGIN_VERSION}/CreateServicePushPlugin.linux64
ARG HTML5_PLUGIN_VERSION=1.4.9
ARG HTML5_PLUGIN_URL=https://github.com/SAP/cf-html5-apps-repo-cli-plugin/releases/download/v${HTML5_PLUGIN_VERSION}/cf-html5-apps-repo-cli-plugin-linux-amd64

WORKDIR /tmp/cf-plugins
RUN curl --fail --show-error --silent --location --proto '=https' --proto-redir '=https' \
      "${MTA_PLUGIN_URL}" -o /tmp/cf-plugins/multiapps-plugin && \
    curl --fail --show-error --silent --location --proto '=https' --proto-redir '=https' \
      "${CSPUSH_PLUGIN_URL}" -o /tmp/cf-plugins/CreateServicePushPlugin && \
    curl --fail --show-error --silent --location --proto '=https' --proto-redir '=https' \
      "${HTML5_PLUGIN_URL}" -o /tmp/cf-plugins/html5-plugin && \
    sha256sum --check --strict sha256sums && \
    chmod +x /tmp/cf-plugins/multiapps-plugin /tmp/cf-plugins/CreateServicePushPlugin /tmp/cf-plugins/html5-plugin && \
    cf install-plugin /tmp/cf-plugins/multiapps-plugin -f && \
    cf install-plugin /tmp/cf-plugins/CreateServicePushPlugin -f && \
    cf install-plugin /tmp/cf-plugins/html5-plugin -f && \
    cf plugins && \
    rm -rf /tmp/cf-plugins

WORKDIR ${USER_HOME}

# allow anybody to read/write/exec at HOME
RUN chmod -R o+rwx "${USER_HOME}"
ENV HOME=${USER_HOME}
