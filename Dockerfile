FROM kalilinux/kali-rolling

ENV DEBIAN_FRONTEND=noninteractive
ENV GO_VERSION=1.22.4

WORKDIR /toolkit

# System deps + native tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl wget git python3 python3-pip python3-venv \
    ruby ruby-dev build-essential libssl-dev libffi-dev \
    golang-go \
    ffuf feroxbuster gobuster whatweb wafw00f \
    dnsutils nmap net-tools \
    && rm -rf /var/lib/apt/lists/*

# Go-based tools
ENV GOPATH=/root/go
ENV PATH=$PATH:/root/go/bin

RUN go install github.com/lc/gau/v2/cmd/gau@latest && \
    go install github.com/tomnomnom/waybackurls@latest && \
    go install github.com/projectdiscovery/katana/cmd/katana@latest && \
    go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest && \
    go install github.com/projectdiscovery/httpx/cmd/httpx@latest

# Python-based tools
RUN pip3 install --break-system-packages wafw00f requests dnspython colorama

# cloud_enum
RUN git clone https://github.com/initstring/cloud_enum.git /opt/cloud_enum && \
    pip3 install --break-system-packages -r /opt/cloud_enum/requirements.txt

# WhatWeb (Ruby gem version as fallback)
RUN gem install bundler && \
    git clone https://github.com/urbanadventurer/WhatWeb.git /opt/WhatWeb && \
    cd /opt/WhatWeb && bundle install || true

COPY wordlists/ /toolkit/wordlists/
COPY tools/recon.py /toolkit/recon.py

VOLUME ["/toolkit/reports"]

ENTRYPOINT ["python3", "/toolkit/recon.py"]
