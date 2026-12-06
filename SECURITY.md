# Security policy

[日本語](SECURITY.ja.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

## Reporting a vulnerability

Please report security vulnerabilities privately through GitHub's private vulnerability reporting: open the repository's **Security** tab and choose **Report a vulnerability**. Do not open a public issue for a security problem.

We will acknowledge the report, investigate, and coordinate a fix and disclosure with you.

A vulnerability that is in an FMU made by kirimasim-ams belongs to that project. See the security policy of [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams/security/policy).

## Supported versions

kirimasim-fmi has not made a release yet. Until it does, only the latest commit on `main` is supported.

## Running a backend on a network

The gRPC protocol has no authentication and no encryption, and a backend does whatever its clients ask: it creates and frees instances, sets variables, steps, and restores states sent to it.

- The mock backend, `python -m kirimasim_fmi.mock`, is for development and tests. It listens on `127.0.0.1` by default, and logs a warning when `--host` names any other address. Do not run it on an address that others can reach, and never on a public one: whoever reaches the port can drive it and use the machine's resources.
- The mock restores a state from JSON, checks every field before it changes anything, and returns `fmi3Error` for a state it cannot read. It never uses pickle, which would run code chosen by the sender.
- The planned `kirimasim-fmi serve` of milestone M4 will run a real FMU. An FMU's state deserializer is C code inside the FMU, so a crafted state could run code on the server. M4 is to listen on a Unix domain socket or `127.0.0.1` by default, to require TLS and a token to listen on a network, and to accept states only from authenticated clients. Until it exists, the [plan](docs/notes/plan.md#m4-processes-and-remote-fmus) describes it, and none of it is implemented.
- An FMU is native code that runs in the process that loads it, with that process's rights. Run only FMUs you trust, as with any other program.
