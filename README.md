# csopencvcpu

OpenCV 5 (CPU) built for every platform

Automated cross-platform build system and CI pipeline recipe for **OpenCV (CPU-only)** (targeting **v5.1.0**), powered by [**csorchestrator**](https://github.com/cscosine/csorchestrator).

---

<!-- cs-template:begin (this block is owned by cs-project-template: do not edit; the rest of the file is the project's) -->
## Getting started

Requires Python 3.11 or newer, Git and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
./setup.sh                    # Windows: .\setup.ps1
source .venv/bin/activate     # Windows: .\.venv\Scripts\Activate.ps1
```

`setup.sh` creates `.venv`, installs the project with its development tools and csorchestrator, and installs the
pre-commit hooks. It installs with uv, which is faster than pip and keeps each package once on the disk for all the
projects. Without uv: `./setup.sh --pip` (Windows: `.\setup.ps1 -Pip`).

Another csorchestrator than the pinned one: `./setup.sh --csorchestrator=<tag, branch or folder of a local clone>`
(Windows: `.\setup.ps1 -CsOrchestrator <...>`).

The recipe, `csopencvcpu_project.py`, says what is built and released. The GitHub workflow is generated from it, by a
pre-commit hook at every commit.

```bash
csorchestrator run            # builds it here
csorchestrator gui            # the same from a window
```

For everything else (part of a build, work on a library, change the recipe, make a release) refer to the csorchestrator
[documentation](https://cscosine.github.io/csorchestrator/) and [README](https://github.com/cscosine/csorchestrator#readme).

Checks and tests:

```bash
pre-commit run --all-files
pytest                        # --run-all: every test, as CI; --run=<marker>: an opt-in group (tests/conftest.py)
```

The shared files (setup, checks, CI, agent rules) come from
[cs-project-template](https://github.com/cscosine/cs-project-template); to bring them to its latest version, on a
branch: `copier update --defaults`.

## Working in VS Code

```bash
./open-code.sh [filter]       # Windows: .\open-code.ps1 [filter]
```

It opens VS Code on a build made by `csorchestrator run`; the filter, a part of its name (`gcc`),
chooses among several. For the first time in a window, the tests and the debugger refer to
[Working in VS Code](https://github.com/cscosine/cs-project-template/blob/main/docs/vscode.md).
<!-- cs-template:end -->

## Overview

**csopencvcpu** builds OpenCV 5 with the modules of opencv_contrib, for the CPU, on Linux, macOS and Windows, and
releases it as a binary package, `opencv`. The recipe, [`csopencvcpu_project.py`](csopencvcpu_project.py), is written with
csorchestrator; the GitHub workflow ([`.github/workflows/csopencvcpu.yml`](.github/workflows/csopencvcpu.yml)) is
generated from it.

```bash
csorchestrator --recipe csopencvcpu_project.py describe         # what each step does
csorchestrator --recipe csopencvcpu_project.py generate github  # the workflow, after a change of the recipe
```

> [!IMPORTANT]
> Do not build OpenCV on your machine (`csorchestrator --recipe csopencvcpu_project.py run`): it takes hours and a lot of
> disk. The tests (`pytest`), the generation of the workflow and a configure alone (below) are enough to check a change; the
> builds run on GitHub.

### Configure alone

A profile of this machine, in `cs-workspace.local.toml` (not committed), stops before the build:

```toml
[profiles.configure]
description = "the checkouts, eigen3, and OpenCV configured"
select = [
  { tag = "checkout" },
  { step = "provide" },
  { step = "build/opencv", actions = ["configure"] },
]
```

`csorchestrator --recipe csopencvcpu_project.py run -p configure --compiler gcc`: OpenCV's summary says the modules and the
libraries it found. Without all of `BUILD_PACKAGES` installed, it finds less than GitHub's builds do.

---

## Architecture & Build Pipeline

### Sources

The cscosine forks [opencv](https://github.com/cscosine/opencv) and
[opencv_contrib](https://github.com/cscosine/opencv_contrib), same layout and same tags: the upstream release, the commits
common to the CPU and the CUDA builds, then the CPU setup (opencv's `cscosine/README.md`). What is built and how (modules,
options, csCMake presets) is in the fork of opencv, `csCMakeProjectSetup.json`. opencv_contrib has no build of its own:
opencv's reads its sources.

### Why these options

The options of OpenCV are in the fork's `csCMakeProjectSetup.json`; the rest is in the recipe. The choices and their reasons:

| Choice | Why |
|---|---|
| The modules of opencv_contrib, `OPENCV_ENABLE_NONFREE` off | The extra modules without the algorithms OpenCV itself marks as not free to use |
| No Python, no Java | A package for C++ projects: their builds would need numpy, a JDK, and an archive for each Python |
| No tests, performance tests, examples, applications | Not part of what a consumer links; the build is hours long already |
| Shared libraries | An application ships only the modules it links |
| `CMAKE_INSTALL_RPATH` = `$ORIGIN` (macOS: `@loader_path`), without the folders of the build | The libraries find each other wherever the archive is unpacked |
| Debug and Release | The other configurations of the csCMake projects link one of these two |
| TBB on | The threads of the parallel loops; on Ubuntu the system's TBB |
| No pkg-config files | The consumers use the CMake package |
| Linux x64: `-march=x86-64`, from csCMake's generic presets | A processor with SSE3, OpenCV's own baseline, is enough. The GCC of GitHub's Ubuntu 26.04 targets AVX2 by default. OpenCV still builds its AVX, AVX2 and AVX-512 code apart and chooses it at run time |
| Windows: the folders of MinGW, MSYS2, Strawberry Perl and Git ignored, no assembler | A runner has them all on the `PATH`, and CMake would take their libraries, which are MinGW's; OpenCV's check of the assembler would take MinGW's too |
| Two lists of Ubuntu packages | The `-dev` ones build OpenCV; what the libraries load is all a consumer needs |
| `libunwind-dev` on Ubuntu 22.04 | GStreamer's `-dev` package needs it; named, so that apt takes it in place of the `libunwind-14-dev` of the runner's image |
| macOS: deployment target 13.3, recorded in the package | The target of the csCMake presets; csCMake checks that a consumer's is not older |
| macOS: nothing of Homebrew, the `freetype` module off | A Mac without Homebrew runs it; what is needed is built in or a framework of the system |
| Every variant built, none mapped on another | A consumer gets the archive of its own compiler and generator |
| Windows: Media Foundation as a videoio plugin, Orbbec cameras off | `opencv_videoio` does not need Media Foundation, which Windows Server Core and the N editions do not have: a program using it starts there; it reads videos through FFmpeg, except on Server Core, which lacks the Video for Windows FFmpeg needs (Motion JPEG only) |

What the forks change in the sources: opencv's `cscosine/README.md`, one line for each commit.

### Version

`OPENCV` in [`csopencvcpu_project.py`](csopencvcpu_project.py) is the version of OpenCV (the same in
[`pyproject.toml`](pyproject.toml)) and of the package `opencv`; `VERSION` is the release's, `<OpenCV>-cpu.<n>`, with `n` our
build level: a rebuild of the same OpenCV (a change of the forks, new providers) is the next `n`. The two forks are tagged
`v<VERSION>` too, on the commits built.

Pushing the tag `v<VERSION>-rc1` builds every variant and publishes a pre-release; `v<VERSION>`, on the same commit, builds
nothing and publishes the files of the last candidate as the final release.

### What a run does

1. **System packages** (Ubuntu): `BUILD_PACKAGES` and the run-time ones. A local run stops here with the command to install
   what is missing; a runner installs it.
2. **Checkout** of csCMake and the two forks in `<workspace>/src`; **eigen3** from the release of
   [third_party_base_libs](https://github.com/cscosine/third_party_base_libs).
3. **Build** of opencv with csCMake's presets, debug and release, installed in `<workspace>/install/<variant>/opencv`.
4. **Sample** ([`sample/`](sample)): built alone on a clean machine against the package just made, and started on
   another one: an image written and read back, a video written and read back, through FFmpeg where OpenCV has it (Linux,
   Windows but Server Core). Where OpenCV's libraries need something the package or its Ubuntu packages do not say, it fails here.
5. **Release**: the package of each variant, then the manifest of all.

The workspace is `_csw/`, locally and on GitHub.

### Build matrix

csCMake's default variants, as every cscosine project: a consumer takes the archive of its own variant.

| OS | Architecture | Compiler | Generator |
|---|---|---|---|
| Ubuntu 22.04, 24.04, 26.04 | `x64` | GCC, Clang | Ninja Multi-Config |
| Ubuntu 22.04, 24.04, 26.04 | `arm64` | GCC, Clang | Ninja |
| Windows 10 | `x64` | MSVC, clang-cl | Visual Studio 2022, 2026 |
| macOS 15, 26 | `arm64` | Apple Clang | Ninja Multi-Config, Xcode |

---

## Consuming csopencvcpu

In the recipe of the project, with csorchestrator:

```python
cv = p.provider("csopencvcpu", version="5.1.0-cpu.1")
p.repo("myLibrary", ref="main").build(...).depends_on(cv["opencv"])
```

On Ubuntu OpenCV uses libraries of the system (FFmpeg, GStreamer, GTK 3, TBB, the image formats). Those it loads
(`RUNTIME_PACKAGES`, `RUNTIME_PACKAGES_OF` per Ubuntu) are in the manifest of the release, and csorchestrator installs them
for the projects that take `opencv`; the `-dev` packages are for the build of OpenCV only. With a new OpenCV or a new Ubuntu,
compare the two lists with what the libraries need: `readelf -d lib/*.so | grep NEEDED`.

Video on Windows: OpenCV reads videos through plugins it loads at run time from the folder of `opencv_videoio` (the
prebuilt FFmpeg, Media Foundation); nothing links them, so a deployment ships them by name. `OpenCVConfig.cmake` lists
them in `OpenCV_VIDEOIO_PLUGINS` (empty on Linux and macOS, where the backends are built in):

```cmake
cs_find_package(myApp PRIVATE OpenCV REQUIRED CONFIG)
cs_deployment(app TARGETS myApp)
if(OpenCV_VIDEOIO_PLUGINS)
  cs_deployment(app PLUGINS ${OpenCV_VIDEOIO_PLUGINS} DESTINATION ${CMAKE_INSTALL_BINDIR})
endif()
```

JPEG on Windows: OpenCV builds its own libjpeg-turbo, whose fast (SIMD) code needs the assembler NASM. GitHub's runner for
Visual Studio 2026 has it, the one for 2022 does not: the packages of 2022 (MSVC and clang-cl) read and write the same JPEG
files, slower.
The other platforms are not affected: Ubuntu uses the system's libjpeg-turbo, macOS needs no NASM.

---

## License

The scripts of this repository are licensed under the [MIT License](LICENSE). OpenCV keeps its own (Apache-2.0).
