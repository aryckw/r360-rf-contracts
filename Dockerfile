# r360-contracts gate image.
#
# The Windows host provides Docker and git and nothing else. protoc, the gRPC plugins,
# the C++ toolchain and Python all live in here, so the agent, a developer and CI run
# byte-identical generation (REQ-CON-010). The base image is pinned by digest because
# "regeneration produces a clean git diff" is only meaningful against a fixed toolchain.
FROM debian:bookworm-slim@sha256:88200866dfff7ea7f5cbcb6ec7c8a701889efe6fe859fe64d6990e4b07ea4171

ENV DEBIAN_FRONTEND=noninteractive

# Anything whose version can change generated output or compiled semantics is pinned:
# protoc, the gRPC plugin, the compiler, cmake, clang-format, the interpreter. Utility
# packages are left unpinned so a security update does not break the build by vanishing
# from the archive; all of them are still declared in docs/dependencies.toml.
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential=12.9 \
      cmake=3.25.1-1 \
      clang-format=1:14.0-55.7~deb12u1 \
      protobuf-compiler=3.21.12-3+deb12u1 \
      libprotobuf-dev=3.21.12-3+deb12u1 \
      protobuf-compiler-grpc=1.51.1-3+b1 \
      libgrpc++-dev=1.51.1-3+b1 \
      python3=3.11.2-1+b1 \
      python3-venv=3.11.2-1+b1 \
      pkg-config \
      make \
      git \
      ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Python toolchain in a venv: Debian's interpreter is externally managed (PEP 668).
COPY requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt
ENV PATH="/opt/venv/bin:${PATH}"
ENV PYTHONDONTWRITEBYTECODE=1

# The source tree is bind-mounted from the Windows host; ownership does not survive
# that boundary, and `make gen-check` needs git to work regardless.
RUN git config --global --add safe.directory '*'

WORKDIR /work
