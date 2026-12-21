# vera-cli

The `vera` command-line interface for the VERA reference toolkit: local demonstrations, eleven executable architecture scenarios, ledger verification with optional trusted-key pinning, and categorical decision replay.

After installation, start with:

```bash
vera --help
vera scenarios
vera demo --ledger /tmp/vera-demo.jsonl --checkpoint /tmp/vera-demo.checkpoint.json
```

The demo uses a fixed public demonstration key. It is not production signer authentication unless an independently trusted public key is supplied during verification.

See the [full quick start](https://github.com/SuperInstance/vera#five-minute-quick-start) and [security boundaries](https://github.com/SuperInstance/vera/blob/main/docs/SECURITY.md).

The source is currently marked `UNLICENSED`, and publication is disabled pending owner decisions.
