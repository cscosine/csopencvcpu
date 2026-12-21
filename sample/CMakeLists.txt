# How the OpenCV of csopencvcpu is used: a project of its own, which csopencvcpu builds alone, on a clean machine,
# against the package just made, and starts on another one.
cmake_minimum_required(VERSION 3.31)
include(csCMakeSetup)
cs_macos_deployment_target(13.3)
project(opencvSample VERSION 1.0.0 LANGUAGES CXX)

include(csCMake)
cs_initialize_project(
  NAMESPACE opencvSample
  CXX_STANDARD 17
  DEFAULT_CONFIG Release
  DEFAULT_COMPILE_PROFILES cscmake_checks_standard
)

cs_add_executable(opencvSample)
cs_find_package(opencvSample PRIVATE OpenCV REQUIRED CONFIG)
cs_target_sources(opencvSample PRIVATE main.cpp)
cs_target_link_libraries(opencvSample PRIVATE opencv_core opencv_imgproc opencv_imgcodecs opencv_videoio)

# the deployment: the program with the libraries it links and the videoio plugins OpenCV loads at run time (Windows:
# FFmpeg, Media Foundation; elsewhere none), next to opencv_videoio, where OpenCV looks for them
cs_deployment(sample TARGETS opencvSample)
if(OpenCV_VIDEOIO_PLUGINS)
  cs_deployment(sample PLUGINS ${OpenCV_VIDEOIO_PLUGINS} DESTINATION ${CMAKE_INSTALL_BINDIR})
endif()
