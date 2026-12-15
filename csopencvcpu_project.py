#!/usr/bin/env python3
"""OpenCV 5 for the CPU (with opencv_contrib) on csorchestrator 1.0, built for every platform against the eigen3 of
third_party_base_libs, released as the package ``opencv``.

    csorchestrator --recipe csopencvcpu_project.py describe
    csorchestrator --recipe csopencvcpu_project.py generate github
"""

from csorchestrator.api.project import Project, standard_profiles
from csorchestrator.api.recipe import Recipe
from csorchestrator.backends.github_workflow import FromGit, Triggers
from csorchestrator.domain.package import Use
from csorchestrator.domain.platform import OsVersion
from csorchestrator.domain.system import On
from csorchestrator.toolbox import cscmake
from csorchestrator.toolbox.cscmake import DEBUG, RELEASE, CsCMake

GIT = "https://github.com/cscosine"
OPENCV = "5.1.0"
VERSION = f"{OPENCV}-cpu.7"
"""Of the release: OpenCV's, then our build level. Its tags, on one commit: ``v<VERSION>-rc1`` builds and publishes a
candidate, ``v<VERSION>`` publishes the last one as the final."""
CSCMAKE_REF = "v1.4.0-rc3"
"""The first csCMake with csCMake in ``<workspace>/src/csCMake`` (its ``src`` layouts)."""
OPENCV_REF = "feature/csorchestrator-1.0"
"""The fork's branch ``cpu`` on csCMake's ``src`` layout, until the move to 1.0 is merged."""
CONTRIB_REF = "cpu"
"""The fork of the extra modules: read by opencv's build, no presets of its own."""

BUILD_PACKAGES = (
    "libavcodec-dev",
    "libavformat-dev",
    "libgstreamer-plugins-base1.0-dev",
    "libgstreamer1.0-dev",
    "libgtk-3-dev",
    "libjpeg-dev",
    "libopenexr-dev",
    "libpng-dev",
    "libswscale-dev",
    "libtbb-dev",
    "libtiff-dev",
    "libwebp-dev",
    "pkg-config",
)
"""Of Ubuntu, to build OpenCV; its consumers do not need them."""

# What the libraries of OpenCV load (the NEEDED of every one of them, readelf -d): the consumers' too. The packages
# these bring (FFmpeg's libavcodec and libavutil, GTK's cairo, gdk-pixbuf and glib) are not repeated; libavcodec must
# not be: a machine may have libavcodec-extra in its place.
RUNTIME_PACKAGES = (
    "libfreetype6",
    "libgstreamer-plugins-base1.0-0",
    "libgstreamer1.0-0",
    "libharfbuzz0b",
    "libjpeg-turbo8",
    "libtbb12",
    "libwebp7",
    "libwebpdemux2",
    "libwebpmux3",
)
"""By the same name on every Ubuntu."""
RUNTIME_PACKAGES_OF = {
    OsVersion.UBUNTU_22_04: (
        "libavformat58",
        "libgtk-3-0",
        "libopenexr25",
        "libopenjp2-7",
        "libpng16-16",
        "libswscale5",
        "libtiff5",
    ),
    OsVersion.UBUNTU_24_04: (
        "libavformat60",
        "libgtk-3-0t64",
        "libopenexr-3-1-30",
        "libpng16-16t64",
        "libswscale7",
        "libtiff6",
    ),
    OsVersion.UBUNTU_26_04: (
        "libavformat62",
        "libgtk-3-0t64",
        "libopenexr-3-1-30",
        "libpng16-16t64",
        "libswscale9",
        "libtiff6",
    ),
}


def create_recipe() -> Recipe:
    p = Project("csopencvcpu", variants=cscmake.default_variants(), git=GIT, depth=1, version=VERSION)
    p.repo("csCMake", ref=CSCMAKE_REF)
    tpl = p.provider("third_party_base_libs", version="0.2.0-rc1")

    contrib = p.repo("opencv_contrib", ref=CONTRIB_REF)
    opencv = p.repo("opencv", ref=OPENCV_REF).build(CsCMake(DEBUG, RELEASE))
    opencv.depends_on(contrib, use=Use.SOURCE).depends_on(tpl["eigen3"], use=Use.BUILD_ONLY)

    opencv.system(apt=BUILD_PACKAGES, use=Use.BUILD_ONLY)
    # GStreamer's -dev needs it; named, so that apt takes it in place of the runner image's libunwind-14-dev
    opencv.system(apt=["libunwind-dev"], when=On(os_version=OsVersion.UBUNTU_22_04), use=Use.BUILD_ONLY)
    opencv.system(apt=RUNTIME_PACKAGES)
    for ubuntu, packages in RUNTIME_PACKAGES_OF.items():
        opencv.system(apt=packages, when=On(os_version=ubuntu))

    opencv.publish(version=OPENCV)  # OpenCV's version file has a name of its own
    return p.recipe(
        profiles=standard_profiles(),
        # Monday 02:00 CET: after third_party_base_libs (01:15), before csfoundation (04:35)
        triggers=Triggers(branches=("main",), schedule="0 1 * * 1"),
        csorchestrator=FromGit("next"),
    )
