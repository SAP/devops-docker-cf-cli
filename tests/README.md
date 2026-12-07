# Download integrity regression tests

Run these optional offline tests with:

```sh
python3 -m unittest discover -s tests -v
```

The tests exercise the Dockerfile's actual download/install commands with fake
downloads and fixture checksums. They check that mismatched checksums and HTTP
failures stop execution before CLI extraction or any plugin installation.

These are regression checks, not runtime enforcement or proof of upstream
authenticity. The Dockerfile's SHA-256 checks enforce integrity, and the real
image build checks the actual downloaded bytes against the committed hashes.
