# Jenkins LTS with Python 3 and git, so the pipeline can build CodeHuddle.
FROM jenkins/jenkins:lts-jdk17

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv python3-pip git \
    && rm -rf /var/lib/apt/lists/*

# Pre-install the plugins the Jenkinsfile uses
RUN jenkins-plugin-cli --plugins \
    git github workflow-aggregator junit timestamper credentials-binding

USER jenkins
