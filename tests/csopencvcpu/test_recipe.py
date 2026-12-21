"""The recipe: what it builds and releases, and what its consumers need of Ubuntu."""

from csorchestrator.domain.consumer_step import ConsumerStep
from csorchestrator.domain.package import Package
from csorchestrator.domain.platform import OsVersion
from csorchestrator.domain.smoke_step import SmokeStep
from csorchestrator.domain.system import needed_by
from csorchestrator.toolbox import cscmake

from csopencvcpu_project import BUILD_PACKAGES, OPENCV, RUNTIME_PACKAGES_OF, VERSION, create_recipe


def test_the_release_is_opencv_alone() -> None:
    (opencv,) = create_recipe().published
    assert (opencv.repo, opencv.package) == ("opencv", Package.BINARIES)
    assert opencv.depends == () and opencv.uses == ()  # eigen3 and opencv_contrib: to build it
    assert VERSION.startswith(f"{OPENCV}-cpu.")


def test_the_consumers_have_what_the_libraries_load_and_nothing_to_build() -> None:
    (opencv,) = create_recipe().published
    for variant in cscmake.default_variants():
        assert variant.platform is not None
        names = {p.name for p in needed_by(opencv.system, variant.platform, "opencv").apt}
        assert not names & set(BUILD_PACKAGES) and not any(n.endswith("-dev") for n in names)
        ubuntu = variant.platform.os_version in RUNTIME_PACKAGES_OF
        assert any(n.startswith("libavformat") for n in names) is ubuntu


def test_every_ubuntu_of_the_variants_has_its_names() -> None:
    built = {v.platform.os_version for v in cscmake.default_variants() if v.platform is not None}
    assert {o for o in built if o.value.startswith("ubuntu")} == set(RUNTIME_PACKAGES_OF)
    assert OsVersion.UBUNTU_22_04 in built


def test_the_sample_is_built_and_started_in_every_variant() -> None:
    steps = create_recipe().steps
    variants = {v.name for v in cscmake.default_variants()}
    sample = "smoke/opencvSample-sample"
    built = {s.variant.name for s in steps if isinstance(s, ConsumerStep) and s.variant}
    started = {s.variant.name for s in steps if isinstance(s, SmokeStep) and s.id == sample and s.variant}
    assert built == started == variants
