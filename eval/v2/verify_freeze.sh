#!/bin/bash
cd "$(dirname "$0")/frozen" && sha256sum -c SHA256SUMS && [ "$(cat strategies.py run_jev.py jev_client.py | sha256sum | cut -d' ' -f1)" = "$(cat COMBINED_HASH)" ] && echo "COMBINED HASH OK"
