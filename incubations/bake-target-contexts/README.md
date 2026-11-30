# Bake target contexts: a local build-graph investigation

Issue: [Sanctuary13](https://github.com/egohygiene/sanctuary/issues/13). Status:
**exploring**, with a pending ownership decision. This is original MIT-licensed
synthetic source, not an application or a published base image.

## What was inspected

Before adding this fixture, main at
`0db2d923e110e49dec823c486ec4084d266f3627` contained no Bake HCL,
Compose definitions, Dockerfiles, `matchering` target, or build-orchestration
draft. The only open PR at inspection, Sanctuary14, concerns legacy intake and
has no build-orchestration source. The original application's configuration
and error log are unavailable here. The issue's `app/base:1.0` pull-denied
example is a reported symptom, not a reproduced defect in current Sanctuary.

This investigation extends the existing [incubation operating documentation](../../docs/incubation-lifecycle.md#build-orchestration-investigations).
If the earlier orchestration draft is supplied later, reconcile these findings
with it; this record does not replace its authority or decide where the
original application belongs.

The observed local environment uses Docker client/Engine28.4.0, Buildx0.31.0,
BuildKit0.24.0, Docker context `default`, and the `docker` builder driver on
Linux/amd64. The relevant inspection commands are:

```sh
docker version
docker context show
docker buildx version
docker buildx ls
```

Do not assume a different context, remote builder, or Docker Desktop instance
shares the same image store.

## The explicit build dependency

The base Dockerfile uses `FROM scratch` and copies a harmless marker. The
consumer Dockerfile uses `FROM base`, then adds a different marker. In
[`docker-bake.hcl`](docker-bake.hcl), the consumer binds that exact alias:

```hcl
contexts = {
  base = "target:base"
}
```

This gives BuildKit the base target's result in the same build graph. It does
not depend on a matching local image tag, a registry, Compose startup order,
or a tarball. Both fixture Dockerfiles avoid `RUN`, downloads, application
code and external base images.

From this directory, inspect the graph and build the default single-platform
consumer:

```sh
docker buildx bake --print
docker buildx bake --progress=plain
```

The resolved graph must contain both `base` and `consumer`, with
`consumer.contexts.base` equal to `target:base` and both `platforms` equal to
`["linux/amd64"]`. The direct build exports the downstream root filesystem to
ignored `out/`; it does not load or publish a runnable image.

For a repeatable downstream smoke with automatic output cleanup, run from the
repository root:

```sh
python3 incubations/bake-target-contexts/smoke.py
```

The smoke checks the actual resolved graph, requires one matching platform,
builds the consumer with a temporary local exporter, and checks that exactly
both marker files survived with their expected bytes. An image that lacks the
base marker cannot pass. `--print-only` checks the resolved graph without a
build; it reports `build: not-run` and cannot substitute for the actual smoke.
The `--file` option accepts a Bake file for targeted regression controls.

## Separate builds are an explicit alternative

If the base and downstream builds must run separately, choose one supported
handoff deliberately:

- Use a builder/driver whose image store can resolve the base. For a supported
  single-platform Docker image export, build the base with `--load` (the Docker
  exporter) and an explicit tag, then verify the downstream selected builder
  can resolve it. Loading the Docker Engine store does not populate an
  independent `docker-container`, remote, or different-context builder store.
- Publish the base to an explicitly selected registry and consume its immutable
  digest when builders cannot share a store. Registry access and publication
  are outside this experiment.
- If transferring a Docker-format archive, load it explicitly into the chosen
  Docker Engine with `docker image load -i base.tar`, then confirm the consumer
  builder uses that store. An OCI-layout archive requires a compatible importer;
  it is not interchangeable with every `docker image load` input. Merely writing
  either archive never makes the base available to another build.

A Compose service `depends_on` controls container startup order. It does not
rewrite a Dockerfile's `FROM` into a Bake target dependency. Use the appropriate
build-context link for Compose-derived build targets too; inspect the resolved
Bake graph rather than relying on runtime service ordering.

These alternatives are documented, not exercised by the recorded proof. The
same-graph target context is the only handoff qualified here. Docker's context
guide also recommends a single multi-stage Dockerfile for ordinary related
stages; separate target contexts are useful when independently described
builds actually need that boundary.

## Platform and output limits

`BUILDPLATFORM` identifies the worker executing build steps; `TARGETPLATFORM`
identifies the requested output platform. They can differ. A build stage pinned
to `FROM --platform=$BUILDPLATFORM` may cross-compile for `TARGETPLATFORM`, but
that requires an explicit supported compiler/toolchain path. These automatic
arguments need `ARG` declarations in a stage when used by its commands.

Docker Desktop builds Linux images on a Linux worker even when the desktop host
is macOS or Windows. A Linux worker does not prove the host is Linux, and a
successful Linux filesystem export does not prove native macOS/Windows runtime
behavior. No Desktop or cross-architecture runtime was tested here.

The fixture defaults to one `linux/amd64` output. `PLATFORM=linux/arm64` can select
a different single target for a separately recorded test; it was not run in
this evidence. There are no platform-specific executables in these scratch
images. Their filesystem smoke does not prove emulation, native execution,
application behavior, or multi-platform release support.

The classic Docker image store cannot retain a multi-platform image index;
containerd image-store support and the exporter must be checked separately.
`--load` is not a universal multi-platform publication path. Select an OCI
layout or registry output when required by the reviewed toolchain, and qualify
it separately. This smoke intentionally accepts one platform and uses the local
filesystem exporter, which is not a container image distribution artifact.

## Recorded results and next review

The machine-readable [evidence receipt](evidence.json) pins the inspected main,
fixture input hashes and observed versions. It contains no local paths or raw
provider logs.

| Check | Result | Evidence / limit |
| --- | --- | --- |
| Current source/target/orchestration-document inspection | Pass | No current `matchering` or original orchestration source was found; no application defect is asserted. |
| Selected Docker context, driver, Buildx and BuildKit inspection | Pass | Context `default`; `docker` driver; versions above. |
| Actual `docker buildx bake --print` | Pass | Both targets and `base = target:base` resolve on matching `linux/amd64`. |
| Actual downstream Bake build and filesystem smoke | Pass | Exactly the base and consumer markers, with expected bytes. No external image pull required. |
| Removed context binding control | Pass | `--print-only` exits1 before any build. |
| Mismatched base/consumer platform control | Pass | `--print-only` exits1 before any build. |
| Mandatory repository incubation validator and unittest suite | Pass | Registered manifest/index plus example;8 existing tests. |
| Original application error/target runtime | Not run | Source/log absent; ownership unconfirmed. |
| Separate-build load/archive/registry alternatives | Not run | Intentional documented alternatives; no store or registry proof inferred. |
| Desktop, arm64 runtime, multi-platform image distribution | Not run | Outside the selected worker/filesystem proof. |

The negative controls use temporary copies of the HCL: remove the
`base = "target:base"` entry, or set only the base platform to `linux/arm64`, then
run `smoke.py --file <temporary-file> --print-only`. Both must refuse; they are
not expected build successes.

For maintainer review: should any reusable build-context validation graduate
to Realm's build environment or Relay's CI adapter, or remain only this
investigation? Neither candidate has accepted ownership. A later original
application investigation should bring its actual repository/target and a
public-safe error excerpt; this fixture needs no private configuration.

## References

- [Docker Bake additional and target contexts](https://docs.docker.com/build/bake/contexts/)
- [Build platforms and cross-compilation](https://docs.docker.com/build/building/multi-platform/)
- [Docker container driver and image output](https://docs.docker.com/build/builders/drivers/docker-container/)
- [OCI and Docker exporters](https://docs.docker.com/build/exporters/oci-docker/)
- [Compose startup dependencies](https://docs.docker.com/compose/how-tos/startup-order/)
