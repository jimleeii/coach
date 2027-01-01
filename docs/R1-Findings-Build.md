---
title: R1 findings, native build risks (T27 to T30)
status: draft
---

# R1 findings, native build risks (T27 to T30)

Results of the prototypes for T27 to T30 of [R1-Tasks.md](R1-Tasks.md), run on 2026-12-31. The prototypes are not product code: they were built from a copy of the repository in a temporary folder, and nothing in `src/`, `tests/`, `packaging/` or CI was changed. The code that later tasks should reuse is at the end.

## Summary

| Task | Met | Open |
|---|---|---|
| T27 | Manual call from a built executable succeeds on Windows x64 with no Python on `PATH`; a trickling stub is cut off at 30 s; redirects refused; CA certificates load from a built executable on Windows x64 and Linux x64 | CA loading on macOS (both) and on ARM64 (Windows, Linux); the CG-16 check itself is not written |
| T28 | Access list read back on Windows x64 and Linux x64; R0-shaped folders tightened; a failure to restrict is detected | macOS and ARM64 legs; the tests are not in `tests/`; real R0 folders were not tightened, by instruction |
| T29 | A test package definition added a fixture role and a fictitious adapter, and built executables on Windows x64 and Linux x64 listed both from hashed data files | The other four targets; `build.py` needs a `--definition` option |
| T30 | Measured and recorded. Median of 100 stand-in plan calls 167 ms on an idle machine | Nothing; see the owner items for the noisy first run |

## Setup

| Item | Windows | Linux |
|---|---|---|
| Machine | Windows 11 10.0.26300, Intel Core Ultra 7 265U, Defender real-time protection on: the machine of the R0 measurements in `RELEASE-NOTES.md` | Docker `python:3.12-bookworm` for the build and full tests; `debian:bookworm-slim` and `fedora:latest`, both without Python, to run the executable; WSL Ubuntu 24.04 for T28 as an ordinary user |
| Python | 3.12.13 (python-build-standalone, through uv). CI uses `setup-python` 3.12 | 3.12.16 in Docker, 3.12.3 in WSL |
| Nuitka | 4.5.1, MinGW64 gcc 15.3. **CI uses MSVC** | 4.5.1, gcc 12.2, glibc 2.36 (CI builds on 22.04, glibc 2.35) |

The executable was built by the repository's `packaging/build.py`, in a copy renamed to `orch-r1-proto` with its own unpack folder and a scratch data folder, so the real per-user data folder and the installed 0.1.1 unpack folder were not touched.

### The developer machine cannot build the product as it is

- Visual Studio 2022 has no `vcvarsall.bat`, and Visual Studio 2026 has no `Microsoft.VCToolsVersion.default.txt`. Nuitka found no usable MSVC with `--msvc=14.3` or `--msvc=latest`.
- The Nuitka download of MinGW64 timed out, and had to be fetched with `curl`.
- MinGW64 then failed on a header that exists, until `NUITKA_CACHE_DIR` was made 11 characters shorter. The likely cause is the 260-character path limit.

SAD section 9.3 calls a local build a supported way to produce the executable. Repairing the MSVC toolset (owner item 4) restores that.

### Trust anchors come from the operating system

A proxy that inspects TLS signs with a private root that only the machine's own certificate store holds. A fixed certificate bundle shipped with the product would not work behind one, so the anchors are read from the operating system store.

## T27. HTTPS from the built executable

### Method

- A prototype `fetch` function (below), compiled into the executable.
- A local TLS stub with a self-signed certificate that trickles one byte a second in the body or in the headers, never completes the handshake, or answers 301, 302, 303, 307 or 308 towards a second endpoint that records requests. The prototype command could add the stub certificate as a test hook.
- One request to each provider's model-list endpoint with no credential and no personal data. A 401 means the TLS handshake and verification succeeded.

### Results

| Case | Windows x64 executable | Linux x64 executable |
|---|---|---|
| Trust anchors loaded | 414 | Fedora 118; Debian slim without the `ca-certificates` package: none, and the call fails closed |
| Providers, no credential | 401 and 401 in 0.28 to 0.34 s, `PATH` empty | Fedora: 401 and 401 with the needed root in the bundle; `SSLCertVerificationError` without it |
| Body trickle, deadline 30 s | `deadline` at 30.02 s, process ended at 30.3 s | `deadline` at 30.0 s, process ended at 30.07 s |
| Header trickle, no handshake (deadline 5 s) | `deadline` at 5.02 s | `deadline` at 5.0 s |
| 301, 302, 303, 307, 308 | Refused; the second endpoint received nothing | Same |
| Untrusted certificate; the same with `SSL_CERT_FILE` naming it | Both rejected | Both rejected |

Two controls, run from source on Windows:

- Plain `urllib` with `timeout=5` against the body trickle returned after **122 s**, when the stub stopped.
- `ssl.create_default_context()` with `SSL_CERT_FILE` set to the stub certificate **accepted the stub** (status 200).

### What it means for the design

- **Do not use `ssl.create_default_context()`.** It lets an environment variable add a trust anchor for a call that carries a credential. Python also documents that it honours `SSLKEYLOGFILE` (not tested). Build `SSLContext(PROTOCOL_TLS_CLIENT)` and load anchors explicitly.
- **Do not rely on the bundled OpenSSL's default paths.** The Debian build looks in `/usr/lib/ssl`, which Fedora does not have. A list of known bundle files works on both. On Windows, `ssl.enum_certificates("ROOT")` filtered to server authentication works.
- The overall deadline has to be a thread that the caller stops waiting for. A socket timeout bounds each operation only.
- urllib follows redirects and resends headers, so the redirect handler must refuse.
- Linux needs the `ca-certificates` package (or equivalent). Say so in the requirements of the release, and report "no trust anchors" as its own reason.
- For T80: one deadline per provider over all pages of its list; run providers concurrently and join each with the time left; bound the response size; put no exception message in a result or log, only the type.
- urllib honours proxy settings from the environment and, on Windows, the registry. With anchors that the environment cannot change, a proxy set that way only tunnels. A proxy that inspects TLS with a private root in the system store sees the credential; that is the user's environment, but the documentation should say it.

### Open

- macOS: not run. Expected to load `/etc/ssl/cert.pem`, unverified. Roots that an administrator added only to the Keychain are probably not in that file, so a Mac that depends on such a root may fail.
- Windows downloads some public roots only when Windows itself first needs them. OpenSSL sees only what is already in the store, so a fresh machine could fail for such a root. Not reproduced.
- The "checked in CG-16" part. Precise change, not tested:

```python
# packaging/probe.py, in __main__, before print(json.dumps(report))
    try:
        tls = importlib.import_module("orchestrator.foundation.tls")  # the product module
        report["trustAnchors"] = tls.context().cert_store_stats()["x509_ca"]
    except Exception:  # noqa: BLE001 - reported as zero
        report["trustAnchors"] = 0

# packaging/smoke.py, in check_helpers, after the planted-module check
    check(report["trustAnchors"] > 0, "no CA certificate loads in the build")
    print(f"trust anchors: {report['trustAnchors']}")
```

Add `orchestrator.foundation.tls` to `[required].modules` in `packaging/package.toml`. The probe needs no network, and CI already runs `smoke.py` on all six targets. The deadline and redirect tests belong in `tests/component/`, with the SSL context injected so no product option can add an anchor.

## T28. User-only access

### Method

- Prototype module (below): on Windows `SetNamedSecurityInfoW` through `ctypes` with a protected list for the user, SYSTEM and Administrators, then a reset of every child to inherited entries; elsewhere `fchmod` 0700 on a descriptor opened with `O_NOFOLLOW`. Both read the result back and raise `OSError` if it is not what was asked.
- Test folders with the R0 layout (store with `.gitignore`, data folder with `trust.toml` and the logs), with extra access planted: Everyone on the folder, Users on one file, a protected subfolder, and a junction or symlink to a folder outside.

### Results

| Check | Result |
|---|---|
| Windows, read back by `GetAce` and by `icacls` | Inheritance blocked; only the user, SYSTEM and Administrators with full control, on the folder, existing children and a new file |
| Windows, through the compiled executable | Same |
| Junction inside the folder; junction given as the folder | Target unchanged; refused |
| Linux as ordinary users, compiled executable | Before: a second user read the store file. After mode 0700: permission denied. The second user could not change the folder |
| WSL, ext4 | 0700 read back |
| WSL, Windows drive (`/mnt/c`, drvfs) | `chmod` had no effect, and the read-back raised `OSError` |

**The real R0 data folder on this machine currently grants read access to another account**, a group that another tool creates, inherited from the profile (read only, not changed). R0 folders do need tightening.

### What it means for T52

- Always read back. A call that returns success is not proof (drvfs; the same is likely on FAT and some network shares).
- Check the folder itself on every run (one read) and walk its contents only when it is not yet restricted. A walk on every plan would break NFR-PRF-03. Consequence: access granted later to a single child is not noticed.
- Never follow a link or junction in the walk, and refuse a linked folder.
- On Linux and macOS the children keep modes such as 0644; the 0700 folder is what blocks other users.
- The file owner is not changed. An owner that is another account could grant itself access again.
- Tightening removes access that some tools rely on; see owner item 2.

### Open

macOS (extended access list entries are not removed by `chmod`, and this is untested) and ARM64. To close: add `tests/component/test_access.py`, which the existing `python -m pytest` step runs on all six targets. It should plant extra access (`icacls <dir> /grant *S-1-1-0:(OI)(CI)R`, or mode 0755), restrict, and read back. For the compiled path, T52 should add to `packaging/smoke.py`, after `init`, a read of the access list of the runner's data folder (`icacls` on Windows, `stat` elsewhere) with an assertion that no other principal is present.

## T29. Data-driven roles and adapters

### Method

- `roles/` (four manifests) and `adapters/` (one descriptor) as `[[include]]` folders.
- A second definition, `package-test.toml`, equal to the first plus two file includes from `tests/fixtures/`: a role into `roles/` and a fictitious client into `adapters/`. `build.py` got a `--definition` option. No file in `src/` differed between the two builds.
- The loader (below) lists names from the compiled hash manifest, not from the folder.

### Results

| Check in the built executable | Windows x64 | Linux x64 |
|---|---|---|
| Lists four shipped roles, the fixture role, both adapters | Yes | Yes |
| Extra file planted in `roles/` | Not listed, never opened | Same |
| File changed, same size and time | Bootstrap keeps it; the hash check rejects it, naming the file | Same |
| File changed, size differs | Bootstrap restores it before the program runs | Same |

A single-file include into a folder that is also included works with Nuitka: both reach the manifest.

### What it means for T58 and T83

- Never list a data folder to discover roles or adapters in a build. List the manifest, read once, hash those bytes and parse the same bytes.
- A source run has no manifest and reads the folder.
- This proves "no change in `src/`" for behaviour that data can express. FR-HST-01 forbids changes outside the adapter folder, which is inside `src/`; T29 forbids any `src/` edit. To satisfy both, a fictitious adapter must be a descriptor only, and T83 should keep per-client behaviour that needs code out of what that adapter requires.
- Shipped adapter descriptors need their own include in `package.toml`.

### Open

Four targets. To close: add the `--definition` option to `build.py` and `smoke.py` (both call `definition.load()` with no argument), commit the test definition with its own `unpack_folder`, have the probe report the role and adapter ids, and add to `ci.yml` after the smoke step:

```yaml
      - name: Build and smoke-test the test package (FR-ROL-05, FR-HST-01)
        shell: bash
        run: |
          python packaging/build.py --definition tests/packaging/package-test.toml --output-dir "$RUNNER_TEMP/dist-test"
          python packaging/smoke.py --definition tests/packaging/package-test.toml --dist "$RUNNER_TEMP/dist-test"
```

This adds one Nuitka build to each leg.

## T30. Warm start of a stand-in plan call

### Method

The stand-in `request plan` in the built executable read a JSON request from standard input, ran R0 initialization, checked the access list of the store and data folder, took the lock (2 s bound), read a ledger (20 tasks, 9 KB), a catalog (200 models), a tier table (100 rows), four role manifests and a skill index (50 skills) with their hash checks, and replaced the ledger atomically with `fsync`. The R0 `request` of the same executable ran as the control.

### Results

| Run | `request` median | Stand-in plan median | Slowest plan |
|---|---|---|---|
| First, started just after builds and a Docker shutdown; 3 sets of 20, one command after the other | 246 ms (sets 251, 290, 233) | 272 ms (sets 259, 270, **421**) | 700 ms |
| Second, idle machine; 5 sets of 20, the two commands alternating | 145 ms (sets 141 to 148) | 167 ms (sets 162 to 171) | 187 ms |
| R0 figure, 0.1.1 built by CI with MSVC (`RELEASE-NOTES.md`) | 197 to 233 ms | none | 362 ms |

The first run of the version took 4466 ms (R0: 2223 to 2483 ms). The first plan, which tightens the two folders, took 171 ms on the idle machine and 610 ms on the busy one.

### What it means

- The planned reads and the lock add about 22 ms to a request. Added to the R0 figures this is about 220 to 260 ms, inside the 500 ms limit and under the 400 ms threshold.
- Not included: schema validation, dispatch rules, masking and log writing. Measure again at T68 and T89, with an executable that CI built.
- The prototype was built with MinGW64, so compare it with its own control, not directly with R0.

## Owner decisions

Items 1, 2, 3 and 5 were accepted as recommended and are D28 to D31 in [R1-Decisions.md](R1-Decisions.md). Item 4 is a choice about one machine and is not recorded there.

1. **SYSTEM in the access list.** NFR-PRV-02 names the current user and administrators; T28 says the test finds only those. Recommended: keep SYSTEM as part of the operating system and say so in the criterion.
2. **Other accounts that tools create.** Tightening removes the group noted under T28. A client that runs its commands under such an account could then not read the store or data folder. Recommended: tighten as NFR-PRV-02 says in R1 (Claude Code and Copilot CLI run as the user, which T24 and T25 should confirm) and decide for Codex in R2.
3. **One T30 set over 400 ms.** One set of 20 had a median of 421 ms on a busy machine; all other sets and both overall medians were under 300 ms. Recommended: accept, no change before slice 3.
4. **MSVC on this machine.** Repair the C++ toolset of one Visual Studio installation if local builds are wanted.
5. **Linux CA certificates.** Recommended: state `ca-certificates` as a requirement of model refresh on Linux, and ship no bundle.

## Code to reuse

The prototype loads nothing outside the standard library. It is not linted to the repository's rules and has no tests.

### T80: HTTPS with an overall deadline

```python
"""T27 prototype: HTTPS with an overall deadline, no redirect, system trust anchors only."""

import os
import ssl
import sys
import threading
import urllib.error
import urllib.request

DEADLINE_SECONDS = 30.0
MAX_BYTES = 4 * 1024 * 1024

# First existing file wins. Debian, Fedora/RHEL, SUSE, macOS/Alpine.
_BUNDLES = (
    "/etc/ssl/certs/ca-certificates.crt",
    "/etc/pki/tls/certs/ca-bundle.crt",
    "/etc/ssl/ca-bundle.pem",
    "/etc/ssl/cert.pem",
)


def context() -> ssl.SSLContext:
    """Verifying context that reads no environment variable (unlike create_default_context)."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)  # CERT_REQUIRED, check_hostname, no anchors
    if sys.platform == "win32":
        server_auth = ssl.Purpose.SERVER_AUTH.oid
        for der, encoding, trust in ssl.enum_certificates("ROOT"):
            if encoding == "x509_asn" and (trust is True or server_auth in trust):
                try:
                    ctx.load_verify_locations(cadata=der)
                except ssl.SSLError:
                    pass  # one bad certificate in the store must not lose the rest
    else:
        bundle = next((p for p in _BUNDLES if os.path.isfile(p)), None)
        if bundle:
            ctx.load_verify_locations(cafile=bundle)
    if not ctx.cert_store_stats()["x509_ca"]:
        raise ssl.SSLError("no trust anchors were found")
    return ctx


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """urllib would resend the Authorization header to the new location."""

    def redirect_request(self, *args: object) -> None:
        return None  # the 3xx surfaces as HTTPError


def fetch(
    url: str,
    headers: dict[str, str] | None = None,
    *,
    deadline: float = DEADLINE_SECONDS,
    ssl_context: ssl.SSLContext | None = None,
) -> dict:
    """One GET, bounded in total time. Returns status and body, or a failure reason."""
    if not url.startswith("https://"):
        raise ValueError("HTTPS only")
    outcome: dict = {}

    def work() -> None:
        try:
            opener = urllib.request.build_opener(
                urllib.request.HTTPSHandler(context=ssl_context or context()), _NoRedirect
            )
            request = urllib.request.Request(url, headers=headers or {})
            # The socket timeout alone bounds each operation only.
            with opener.open(request, timeout=deadline) as response:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    outcome.update(failure="too_large")
                else:
                    outcome.update(status=response.status, body=body)
        except urllib.error.HTTPError as error:
            failure = "redirect_refused" if 300 <= error.code < 400 else "http_status"
            outcome.update(status=error.code, failure=failure)
            error.close()
        except Exception as error:  # noqa: BLE001 - a provider fault is a result
            reason = getattr(error, "reason", error)
            outcome.update(failure=type(reason).__name__)  # never the message: may echo input

    # A daemon thread covers name lookup, connect, handshake, headers and body alike.
    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(deadline)
    if thread.is_alive():
        return {"failure": "deadline"}
    return outcome
```

### T52: user-only access

```python
"""T28 prototype: user-only access to a folder, through the operating system API."""

import os
import stat
import sys
from pathlib import Path

from orchestrator.foundation import locator

SYSTEM, ADMINISTRATORS = "S-1-5-18", "S-1-5-32-544"

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    _advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _P = ctypes.c_void_p
    _PP = ctypes.POINTER(ctypes.c_void_p)
    _D = wintypes.DWORD
    _kernel.GetCurrentProcess.restype = wintypes.HANDLE
    _kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel.LocalFree.argtypes = [_P]
    _advapi.OpenProcessToken.argtypes = [wintypes.HANDLE, _D, ctypes.POINTER(wintypes.HANDLE)]
    _advapi.GetTokenInformation.argtypes = [
        wintypes.HANDLE, ctypes.c_int, _P, _D, ctypes.POINTER(_D)]
    _advapi.ConvertSidToStringSidW.argtypes = [_P, ctypes.POINTER(wintypes.LPWSTR)]
    _advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        wintypes.LPCWSTR, _D, _PP, _P]
    _advapi.GetSecurityDescriptorDacl.argtypes = [
        _P, ctypes.POINTER(wintypes.BOOL), _PP, ctypes.POINTER(wintypes.BOOL)]
    _advapi.SetNamedSecurityInfoW.argtypes = [
        wintypes.LPWSTR, ctypes.c_int, _D, _P, _P, _P, _P]
    _advapi.SetNamedSecurityInfoW.restype = _D
    _advapi.GetNamedSecurityInfoW.argtypes = [
        wintypes.LPCWSTR, ctypes.c_int, _D, _PP, _PP, _PP, _PP, _PP]
    _advapi.GetNamedSecurityInfoW.restype = _D
    _advapi.GetAce.argtypes = [_P, _D, _PP]
    _advapi.GetSecurityDescriptorControl.argtypes = [
        _P, ctypes.POINTER(wintypes.WORD), ctypes.POINTER(_D)]
    _advapi.InitializeAcl.argtypes = [_P, _D, _D]

    _SE_FILE_OBJECT, _DACL = 1, 0x4
    _PROTECTED, _UNPROTECTED = 0x80000000, 0x20000000

    def _sid_text(sid: int) -> str:
        text = wintypes.LPWSTR()
        if not _advapi.ConvertSidToStringSidW(sid, ctypes.byref(text)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return text.value
        finally:
            _kernel.LocalFree(text)

    def user_sid() -> str:
        token = wintypes.HANDLE()
        if not _advapi.OpenProcessToken(_kernel.GetCurrentProcess(), 0x8, ctypes.byref(token)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            buffer, size = ctypes.create_string_buffer(256), _D()
            token_user = 1
            if not _advapi.GetTokenInformation(token, token_user, buffer, 256, ctypes.byref(size)):
                raise ctypes.WinError(ctypes.get_last_error())
            return _sid_text(ctypes.c_void_p.from_buffer(buffer).value)
        finally:
            _kernel.CloseHandle(token)

    def _set(path: Path, flags: int, dacl: object) -> None:
        status = _advapi.SetNamedSecurityInfoW(
            str(path), _SE_FILE_OBJECT, _DACL | flags, None, None, dacl, None)
        if status:
            raise ctypes.WinError(status)

    def _restrict_folder(folder: Path) -> None:
        inherit = "OICI"
        sddl = "D:P" + "".join(
            f"(A;{inherit};FA;;;{who})" for who in (user_sid(), SYSTEM, ADMINISTRATORS))
        descriptor, dacl = ctypes.c_void_p(), ctypes.c_void_p()
        present, defaulted = wintypes.BOOL(), wintypes.BOOL()
        if not _advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
                sddl, 1, ctypes.byref(descriptor), None):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            if not _advapi.GetSecurityDescriptorDacl(
                    descriptor, ctypes.byref(present), ctypes.byref(dacl),
                    ctypes.byref(defaulted)):
                raise ctypes.WinError(ctypes.get_last_error())
            _set(folder, _PROTECTED, dacl)
        finally:
            _kernel.LocalFree(descriptor)

    def _reset_child(path: Path) -> None:
        """Drop explicit entries and take the parent's again."""
        empty = ctypes.create_string_buffer(8)
        if not _advapi.InitializeAcl(empty, 8, 2):
            raise ctypes.WinError(ctypes.get_last_error())
        _set(path, _UNPROTECTED, empty)

    def entries(path: Path) -> tuple[bool, list[tuple[int, int, str]]]:
        """(inheritance is blocked, [(ace type, ace flags, SID)]) read back from the system."""
        dacl, descriptor = ctypes.c_void_p(), ctypes.c_void_p()
        status = _advapi.GetNamedSecurityInfoW(
            str(path), _SE_FILE_OBJECT, _DACL, None, None, ctypes.byref(dacl), None,
            ctypes.byref(descriptor))
        if status:
            raise ctypes.WinError(status)
        try:
            control, revision = wintypes.WORD(), _D()
            if not _advapi.GetSecurityDescriptorControl(
                    descriptor, ctypes.byref(control), ctypes.byref(revision)):
                raise ctypes.WinError(ctypes.get_last_error())
            if not dacl.value:
                return False, [(0, 0, "S-1-1-0")]  # no DACL means everyone
            count = ctypes.c_ushort.from_address(dacl.value + 4).value
            found = []
            for index in range(count):
                ace = ctypes.c_void_p()
                if not _advapi.GetAce(dacl, index, ctypes.byref(ace)):
                    raise ctypes.WinError(ctypes.get_last_error())
                kind = ctypes.c_ubyte.from_address(ace.value).value
                flags = ctypes.c_ubyte.from_address(ace.value + 1).value
                found.append((kind, flags, _sid_text(ace.value + 8)))
            return bool(control.value & 0x1000), found
        finally:
            _kernel.LocalFree(descriptor)


def is_restricted(folder: Path) -> bool:
    """Cheap check of the folder itself: one read, no walk."""
    if sys.platform != "win32":
        status = os.lstat(folder)
        return (stat.S_ISDIR(status.st_mode) and status.st_uid == os.getuid()
                and not status.st_mode & 0o077)
    protected, found = entries(folder)
    allowed = {user_sid(), SYSTEM, ADMINISTRATORS}
    return protected and all(sid in allowed for _, _, sid in found)


def restrict(folder: Path) -> None:
    """Restrict ``folder`` and what is in it; raise OSError unless the read-back agrees."""
    if locator.is_link(folder):
        raise OSError(f"refusing to change access through a link: {folder}")
    if sys.platform != "win32":
        descriptor = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fchmod(descriptor, 0o700)
        finally:
            os.close(descriptor)
    else:
        _restrict_folder(folder)
        pending = [folder]
        while pending:
            with os.scandir(pending.pop()) as listing:
                for entry in listing:
                    child = Path(entry.path)
                    if locator.is_link(child):
                        continue  # never follow a link or junction out of the folder
                    _reset_child(child)
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(child)
    if not is_restricted(folder):
        raise OSError(f"access was not restricted: {folder}")
```

### T58 and T83: shipped data files

```python
"""T29 prototype: shipped data files, listed from the compiled manifest and hash-checked."""

import hashlib
import json

from orchestrator.foundation import locator, package_manifest


class DataError(Exception):
    """A shipped data file cannot be relied on."""


def _names(prefix: str) -> list[str]:
    built = package_manifest.FILE_HASHES
    if built is None:
        if locator.is_compiled():
            raise DataError("the program was built without a manifest")
        root = locator.package_root()  # source run: the checkout is the truth
        return sorted(p.relative_to(root).as_posix() for p in (root / prefix).glob("*.json"))
    return sorted(n for n in built if n.startswith(prefix + "/") and n.endswith(".json"))


def read(name: str) -> dict:
    """Read once, hash those bytes, parse those bytes."""
    try:
        data = locator.package_root().joinpath(*name.split("/")).read_bytes()
    except OSError as error:
        raise DataError(f"{name}: missing") from error
    built = package_manifest.FILE_HASHES
    if built is not None and hashlib.sha256(data).hexdigest() != built.get(name):
        raise DataError(f"{name}: differs from what was built into the program")
    return json.loads(data)


def load_all(prefix: str) -> dict[str, dict]:
    """Every descriptor under ``prefix``; a file that was not built in is never opened."""
    return {name: read(name) for name in _names(prefix)}
```
