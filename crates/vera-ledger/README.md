# vera-ledger

Hash-chained JSONL decision evidence for VERA, with sequence and truncation checks, Ed25519 checkpoints, and independent trusted-public-key verification.

Embedded-key verification proves self-consistency only. Pin an independently trusted key to authenticate a signer. A checksum or signature does not establish semantic correctness or physical safety.

See the [evidence and replay guide](https://github.com/SuperInstance/vera#evidence-authentication-and-replay) and [tampering tutorial](https://github.com/SuperInstance/vera/blob/main/tutorials/05-tampering-and-truncation.md).

The source is currently marked `UNLICENSED`, and publication is disabled pending owner decisions. Never package production private keys or sensitive ledgers.
