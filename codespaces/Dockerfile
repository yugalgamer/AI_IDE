FROM ubuntu:22.04

# Avoid warnings by switching to noninteractive
ENV DEBIAN_FRONTEND=noninteractive

# Set environment variables
ENV HOME=/home/vedx
ENV USER=vedx
ENV PATH="${PATH}:/home/vedx/.local/bin"

# Install basic packages
RUN apt-get update && apt-get install -y \
    apt-utils \
    build-essential \
    curl \
    git \
    gnupg2 \
    lsb-release \
    sudo \
    unzip \
    wget \
    zip \
    python3 \
    python3-pip \
    python3-venv \
    nodejs \
    npm \
    # Clean up
    && apt-get autoremove -y \
    && apt-get clean -y \
    && rm -rf /var/lib/apt/lists/*

# Install global npm packages
RUN npm install -g yarn typescript nodemon

# Create a non-root user
RUN groupadd --gid 1000 vedx \
    && useradd --uid 1000 --gid 1000 -m vedx \
    && echo vedx ALL=\(root\) NOPASSWD:ALL > /etc/sudoers.d/vedx \
    && chmod 0440 /etc/sudoers.d/vedx

# Set up shell
RUN chsh -s /bin/bash vedx

# Switch to non-root user
USER vedx
WORKDIR /home/vedx

# Set up git config
RUN git config --global init.defaultBranch main \
    && git config --global pull.rebase false

# Create project directory
RUN mkdir -p /home/vedx/project
WORKDIR /home/vedx/project

# Set bash as the default shell
SHELL ["/bin/bash", "-c"]

# Start command - keep container running
CMD ["sleep", "infinity"]