FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

# התקנת החבילות הנכונות
RUN apt-get update && apt-get install -y \
    iproute2 \
    net-tools \
    iputils-ping \
    traceroute \
    rsync \
    lsof \
    psmisc \
    procps \
    curl \
    rename \
    systemd \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /root