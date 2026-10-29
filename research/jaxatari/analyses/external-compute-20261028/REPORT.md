# External compute for Atari evaluations and Codex learning

Researched 28 October 2026, Europe/Berlin. Repository source reviewed at
`8d5e350e3da8d1aa4446d23335f7d13ccb1fe408` on main. This is a feasibility
review and proposed design. No external account was accessed, software installed,
job submitted, policy executed, or production route changed. Account entitlements
and remote performance have not been measured. Source identities and reading
pointers are in [EVIDENCE.json](EVIDENCE.json).

**Recommendation.** Offload frozen-policy evaluations first. A private GitHub
Actions macOS worker is the closest platform match to the existing harness, but
its included allowance needs checking before use. A qualified Linux evaluator
would open better recurring CPU options: Kaggle batch scripts, Modal Functions,
and Codespaces. Colab now has an official CLI; its variable free resources make
it an opportunistic backend. Move a complete learner only after the evaluation
worker and its information boundary work reliably.

## What this project actually needs

The local learner writes Python policies through Codex; the model runs at the
model provider. A GPU on the execution host does not accelerate that reasoning.
The expensive local work includes simulator transitions, JAX compilation, Python
policy calls, observation decoding, JSON/IPC, and writing evidence.

The common runtime unconditionally sets `JAX_PLATFORMS=cpu` before importing JAX
in `src/jaxatari_harness/environments/runtime.py:13`. Renting or receiving a GPU
does not change that selection. The
[27 October evaluator review](../batched-evaluator-20261027/REPORT.md) found
substantial host work and no sustained end-to-end 20-lane throughput/RSS study.
GPU throughput and useful concurrency remain open measurements. Offloading can
relieve the laptop even if a remote episode is no faster.

The existing final evaluator calls `PolicyProcess`, which rejects platforms
other than Darwin or a missing `/usr/bin/sandbox-exec`. The worker installs
Seatbelt through `/usr/lib/libsandbox.dylib` before reading submitted source.
Therefore even frozen evaluations cannot run unchanged on Ubuntu, Kaggle,
Colab, Modal, or Codespaces. A Linux port needs equivalent protection against
reading seeds, native state, evaluator files and credentials, and against network
or subprocess access. A container containing both evaluator and policy does not
by itself enforce that internal information boundary.

The learner preflight additionally pins Python 3.12, uses macOS filesystem paths
and `/bin/zsh`, and checks the same sandbox profile used for `codex exec`.
Some other backends and process-lifetime checks explicitly require Darwin.
The macOS Actions option avoids a Linux rewrite, but still needs installation,
dependency, sandbox and runtime qualification. A copied macOS virtual environment
is not a portable dependency installation.

The 23 October runtime package machinery can export exact selected framework
bytes and manifests. Its review explicitly excludes provision of the simulator,
external assets, interpreter and CLI. Production still uses installed pinned
sources. A source package is useful preparation for remote distribution, not
proof that a fresh cloud host is an admitted installation.

## Options and current limits

| Service | Free resource model | Trigger and duration | Fit for this repository |
| --- | --- | --- | --- |
| GitHub Actions, macOS | Standard runners free for public projects; private projects use included allowance | Workflow dispatch/API/CLI; hosted VM jobs up to 6 h | Closest platform match; proposed first small evaluation pilot |
| GitHub Actions, Linux | Public standard runner: 4 CPU/16 GB; private: 2 CPU/8 GB; private allowance depends on plan | Same dispatch; matrix jobs available | Useful after Linux isolation port; no free standard GPU |
| Kaggle | Free notebook CPU/GPU resources, account quotas | Official CLI submits scripts and retrieves outputs; documented CPU/GPU sessions up to 12 h | Strong candidate for finite evaluation batches after Linux port |
| Modal Functions | $30 recurring monthly Starter compute credit | Python SDK/CLI; function timeout configurable up to 24 h | Strong automation candidate after Linux port; resource sizes configurable |
| GitHub Codespaces | Personal Free: 120 core-hours/month; Pro: 180 | CLI/SSH development environment | About 60/90 h on 2 cores; useful private development and supervised runs after Linux port |
| Google Colab | Variable free CPU/accelerator availability | Official Colab CLI; free notebooks at most 12 h, potentially shorter | Useful experimental backend; no dependable free service capacity |
| Lightning AI | One free CPU Studio, 4 CPU/16 GB | SSH/IDE/SDK; free Studio needs restart every 4 h | Useful persistent workspace for short batches after Linux port |
| Oracle Always Free | Current A1 offer: 2 Arm OCPUs/12 GB total | Normal VM, SSH and OCI CLI | Possible persistent worker; availability, reclamation and Arm qualification matter |

Specifications are provider documentation, not guaranteed account allocations.
The repository describes itself as private in CONTRIBUTING.md; its actual GitHub
plan and remaining quotas were not queried. Public Actions pricing is a separate
scenario and is not a reason to expose this private research repository.

**GitHub Actions.** Free/Pro private plans list 2,000/3,000 included monthly
minutes, shared across the owner's workloads. Parallel jobs consume aggregate
usage; ten simultaneous ten-minute Linux jobs consume about 100 minutes.
Free/Pro artifact allowances are 500 MB/1 GB. Standard Arm Mac runners provide
3 M1 cores and 7 GB RAM; standard Intel Macs have 4 cores and 14 GB.
These sizes can still constrain JAX process concurrency.
[Runner specifications](https://docs.github.com/en/actions/reference/runners/github-hosted-runners),
[billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions),
[limits](https://docs.github.com/en/actions/reference/limits).

macOS is more costly than Linux in private Actions usage. Published overage rates
are currently $0.062/minute for standard Macs versus $0.006 for standard x64
Linux. Do not convert the included minute headline into equal Mac wall hours:
check account metering and remaining allowance. Larger/GPU runners are paid and
cannot consume included standard-runner minutes.
[Runner pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing).

Project policy evaluation has a plausible connection to testing the repository's
software. That is an inference, not GitHub approval for unrestricted research
compute: Actions terms restrict hosted use to the associated software lifecycle
and prohibit disproportionate server burden. Treat it as bounded project
evaluation rather than an always-on general compute farm.
[Actions terms](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features#actions).

`workflow_dispatch` supports `gh workflow run`, with inputs, and REST dispatch.
The workflow must exist on the default branch. A proposed evaluator workflow
could receive a reservation ID and immutable job-manifest reference; neither
such a workflow nor an upload endpoint exists from this review.
[Manual dispatch](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).

**Kaggle.** Its notebook documentation lists 4 CPU cores/30 GB RAM for CPU
sessions, a 12-hour CPU/GPU run limit, and 20 GB saved output under
`/kaggle/working`. The GPU guide describes a weekly quota commonly around
30 hours, varying with resources. These are not promises of a particular GPU,
unlimited CPU hours or immediate availability.
[Notebook resources](https://www.kaggle.com/docs/notebooks),
[GPU quota](https://www.kaggle.com/docs/efficient-gpu-usage).

The supported batch flow is `kaggle kernels push -p JOB_DIRECTORY`,
`kaggle kernels status OWNER/SLUG`, then `kaggle kernels output OWNER/SLUG -p OUTPUT`.
Metadata supports Python scripts, private visibility and explicit internet
enablement. Use a distinct job/version identity and retain it when downloading:
reusing a mutable slug's latest output is insufficient scientific identity.
Outbound internet and account permissions must be checked before considering a
full Codex learner. GPU labels in CLI docs include restricted hardware; a listed
label is not evidence of a free account's entitlement.
[CLI commands](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md),
[metadata](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels_metadata.md).

**Modal.** Starter includes $30/month in recurring compute credits. CPU Function
pricing is $0.0000131 per physical core-second (two vCPU equivalent) plus
$0.00000222 per GiB-second. An illustrative continuously billed allocation of
2 physical cores and 16 GiB costs about $0.222/hour: roughly 135 worker-hours
within $30 before other usage. This is arithmetic, not observed throughput or
an entitlement to 135 completed evaluation hours. Sandbox CPU/memory rates are
about three times Function rates; choose the intended product explicitly.
Academic applicants can seek additional credits.
[Pricing](https://modal.com/pricing).

Function timeouts default to five minutes and can be set to 24 hours.
`modal run --detach` lets an ephemeral app survive its submitting client exiting.
That directly addresses laptop sleep. Ordinary connected `modal run` may stop
when its client disconnects. Persist per-episode outputs remotely; a final local
download is insufficient protection against interruption. Any provider-level
re-execution must respect the project's reservation/failure rules.
[Timeouts](https://modal.com/docs/guide/timeouts),
[CLI lifecycle](https://modal.com/docs/guide/apps).

**Codespaces.** The personal-account allowances are core-hours, so a 4-core
machine uses them twice as quickly as a 2-core one. Free includes 15 GB-month
storage; Pro includes 20. This is a Linux development environment with ongoing
compute/storage metering, rather than a free GPU service. It is attractive for
preparing a remote installation and debugging a learner in a stable workspace.
[Billing and core multipliers](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces).

**Colab.** Google launched its official CLI on 5 June 2026 and explicitly
describes use by Codex and other terminal agents. It supports remote script
execution, file transfer and log recovery. The official command surface includes
`colab new`, `colab exec -f FILE`, `colab download` and `colab stop`.
The CLI runs on Linux/macOS. `exec -f` sends that file's contents; it does not
implicitly transfer a repository, assets and dependency installation.
[Google announcement](https://developers.googleblog.com/introducing-the-google-colab-cli/),
[CLI](https://github.com/googlecolab/google-colab-cli).

Free Colab capacity and hardware vary; sessions can end before the 12-hour
maximum. The FAQ still restricts SSH/remote desktops and distributed workers on
free runtimes without a positive compute-unit balance. The official CLI is
documented, but its existence does not establish unlimited free unattended
service or an exemption for its SSH feature. Prefer the documented execution
path; verify current account eligibility before relying on it. Paid high-memory
requests are not a free resource promise.
[Resource and activity limits](https://research.google.com/colaboratory/faq.html).

CLI backend authentication and in-VM Google Cloud authentication are separate.
Its authentication documentation supports OAuth and ADC. Browser consent or
cached credentials are still needed; CLI availability does not make first-time
account setup unattended. Pin the version and check its help: the README and
authentication design document disagree on the default auth provider.
[Authentication design](https://github.com/googlecolab/google-colab-cli/blob/main/docs/04_automation_and_utility.md).

**Lightning AI.** Its free CPU Studio can be useful without a card, but the
four-hour restart requirement prevents treating it as one uninterrupted
always-running worker. GPU promotion credits are introductory: the pricing FAQ
lists 5 credits on registration and 25 more after adding a card, expiring after
12 months. The headline “up to 80 GPU hours” is not a recurring monthly grant.
[Current pricing and FAQ](https://lightning.ai/pricing/).

**Oracle.** Current documentation gives 1,500 A1 OCPU-hours and 9,000 GB-hours
monthly, equivalent to 2 OCPUs and 12 GB continuously. Do not assume the older
4-core/24-GB offer. Capacity can be unavailable in the home region; idle
instances can be reclaimed. The Linux Arm installation, dependency wheels and
policy isolation would need qualification. This buys persistence more than high
parallel throughput.
[Always Free resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm).

## Complete Codex learning runs

Running Codex remotely is supported in principle. Official documentation provides
`codex exec` for scripts and CI and a GitHub Action that installs/invokes it.
That establishes an execution mechanism, not compatibility with this project's
pinned learner launcher. Pin and qualify the CLI version rather than replacing
the current launcher with the Action's default prompt and permission settings.
[Non-interactive execution](https://developers.openai.com/codex/noninteractive/),
[Codex GitHub Action](https://developers.openai.com/codex/github-action/).

Free host compute and model access are separate budgets. API authentication uses
the API account's billing. ChatGPT-managed Codex access is also documented for
trusted private automation, but requires preserving refreshed auth securely and
serializing use of a copied auth file. That advanced workflow is explicitly
unsuitable for public/open-source repositories. Do not put credentials in job
bundles, published notebooks, policies, logs or evaluation artifacts.
[Managed account CI authentication](https://learn.chatgpt.com/docs/auth/ci-cd-auth).

A local learner with trusted remote evaluation tools is an intermediate option:
keep model authentication local and send bounded experiment requests through the
trusted broker. The capsule currently has no network access, so broker integration
is required. A per-action network round trip would be a poor first design; ship
a complete frozen episode or batch and return contract-approved feedback.
Learning experiments need their existing feedback restrictions, not final-panel
data. Faster experiments under the same learning wall-clock budget change how
many trials a learner can complete; remote learning is a new resource condition.

Codex Cloud is another supported host for coding tasks and can continue while
the laptop sleeps. Its environment documentation covers dependencies, private
repositories and network configuration. The reviewed docs do not establish a
guaranteed GPU allocation, this project's sandbox compatibility, or a compute
entitlement suitable for sustained Atari production runs. It is worth considering
for port development, not assuming as an already-qualified evaluation farm.
[Cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environments).

## Proposed remote evaluation boundary

The repository currently authorizes run execution only on the designated local
research machine. This research request authorizes investigation, not a remote
launch. A future remote-worker contract must explicitly supersede that execution
restriction for admitted backends while retaining local reservation authority.

1. The local coordinator reserves a finite job in the existing locked registry.
   The worker receives assigned seeds, limits and a job identity; it never creates
   or reconstructs a registry and never allocates replacement seeds.
2. Export exact policy, evaluator, projection/control and simulator/asset bytes,
   dependency locks and an immutable job manifest. Use a bounded source selection;
   historical findings and private panels do not enter an independent learner's
   capsule. Preserve old implementation pins for old contracts.
3. Start one bounded job initially. Keep policy execution separate from the
   trusted evaluator and from upload/model credentials. Provider VM isolation
   protects other tenants; it does not establish the policy/evaluator boundary.
4. Persist per-episode status, return, frames, termination/censor/failure,
   source hashes, OS/architecture, Python/JAX/jaxlib versions, accelerator and
   provider attempt ID. Upload completed evidence before provider teardown.
5. Import into the authoritative local `.runs/` catalog with manifest validation
   and duplicate rejection. A disconnected submission is “unknown” until
   reconciled, not permission to repeat it. Preserve failed/partial attempts;
   disable automatic resubmission. Keep provider retries/restarts explicit.

Start with complete episodes as units. Split a large panel into finite
predeclared shards that fit job limits, balancing compilation/setup duplication
against termination risk. Do not silently restart an interrupted episode on the
same reserved seed or claim that a generic checkpoint resumes this simulator.

Qualification should answer specific questions: does the sandbox deny hidden
data and credentials, does the pinned environment load, do synthetic transition
and aggregation fixtures preserve semantics, and does a small separately reserved
diagnostic match the declared seed/control/projection behavior? Measure actual
end-to-end time, peak memory and setup cost once. Do not promise cross-platform
or accelerator equivalence from a successful import or one matching episode.

## Practical order

1. Prepare a frozen-evaluation export/import contract and zero-frame packaging
   preflight. This is shared work whichever provider wins.
2. Qualify one private GitHub macOS worker if the remaining allowance permits.
   This tests offloading while retaining the existing Seatbelt boundary.
3. Qualify Linux policy isolation, then compare one CPU job on Kaggle and Modal.
   Codespaces is useful for development; Lightning for shorter supervised batches;
   Oracle if persistent VM availability is attractive.
4. Consider accelerator batching only after end-to-end CPU measurements justify
   it. Use the prior batched-evaluator design, not changed upstream wrappers.
5. Move full learning only after export, status recovery, auth and resource-budget
   semantics are established. Retain remote hardware as an explicit study factor.

For larger sustained work, institutional compute allocations or research grants
can be more appropriate than consumer free tiers. Google's TPU Research Cloud
offers free TPUs to accepted researchers with research-sharing expectations, but
the present host-driven CPU evaluator would need substantial work to benefit.
[TPU Research Cloud](https://sites.research.google/trc/). Google Cloud's ordinary
always-free VM is only an e2-micro; GPU/TPU usage is excluded, and new-customer
credits are temporary.
[Google Cloud free program](https://docs.cloud.google.com/free/docs/free-cloud-features).

All implementation, account setup, actual qualification and remote execution
remain proposed. This review consumed zero game frames, policy calls, learner
model calls or seed reservations.
