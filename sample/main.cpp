// How OpenCV is used: an image drawn, written as PNG and read back (imgcodecs), converted (imgproc), then a short
// video written as Motion JPEG and read back (videoio), on every platform. Where OpenCV reads videos through FFmpeg
// (Linux, and Windows: its plugin, shipped next to opencv_videoio, which needs Video for Windows: Windows Server Core
// does not have it), the video is read through FFmpeg too. It says the backends of videoio it finds, and ends with 0
// and "opencv sample: passed" when everything works.

#include <opencv2/core.hpp>
#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>
#include <opencv2/videoio.hpp>
#include <opencv2/videoio/registry.hpp>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#endif

#include <algorithm>
#include <iostream>
#include <string>
#include <vector>

namespace {

constexpr int kSize = 64;
constexpr int kSquare = 16;
constexpr int kFrames = 10;
constexpr int kFps = 10;

// where OpenCV reads videos through FFmpeg
bool ffmpegExpected() {
#if defined(_WIN32)
  // the plugin links Video for Windows (avicap32.dll), which Windows Server Core does not have
  const HMODULE videoForWindows = LoadLibraryExW(L"avicap32.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
  if (videoForWindows == nullptr) {
    std::cout << "FFmpeg: not on this Windows (no Video for Windows)\n";
    return false;
  }
  FreeLibrary(videoForWindows);
  return true;
#elif defined(__linux__)
  return true;
#else
  return false;
#endif
}

// a white square on black, moved right by the frame's index
cv::Mat frame(int index) {
  cv::Mat image(kSize, kSize, CV_8UC3, cv::Scalar::all(0));
  cv::rectangle(image, cv::Rect(index * 4, kSquare, kSquare, kSquare), cv::Scalar::all(255), cv::FILLED);
  return image;
}

bool fail(const std::string &what) {
  std::cerr << "opencv sample: failed, " << what << '\n';
  return false;
}

bool images() {
  const cv::Mat image = frame(3);
  if (!cv::imwrite("sample.png", image)) {
    return fail("the PNG not written");
  }
  const cv::Mat back = cv::imread("sample.png");
  if (back.empty() || back.size() != image.size()) {
    return fail("the PNG not read back");
  }
  cv::Mat difference;
  cv::absdiff(image, back, difference);
  if (cv::countNonZero(difference.reshape(1)) != 0) {
    return fail("the PNG read back is not the image written");
  }
  cv::Mat gray;
  cv::cvtColor(back, gray, cv::COLOR_BGR2GRAY);
  if (cv::countNonZero(gray) != kSquare * kSquare) {
    return fail("the gray image is not the square");
  }
  std::cout << "images: PNG written and read back, converted to gray\n";
  return true;
}

void backends() {
  std::cout << "videoio backends:";
  std::vector<cv::VideoCaptureAPIs> said;
  for (const cv::VideoCaptureAPIs api : cv::videoio_registry::getBackends()) {
    if (std::find(said.begin(), said.end(), api) == said.end()) {
      said.push_back(api);
      std::cout << ' ' << cv::videoio_registry::getBackendName(api);
    }
  }
  std::cout << '\n';
#ifdef _WIN32
  // a plugin, which needs Media Foundation: Windows has it, Windows Server Core and the N editions do not
  std::cout << "Media Foundation: "
            << (cv::videoio_registry::hasBackend(cv::CAP_MSMF) ? "loaded" : "not on this Windows") << '\n';
#endif
}

bool read(int api, const std::string &name) {
  cv::VideoCapture capture("sample.avi", api);
  if (!capture.isOpened()) {
    return fail("the video not opened by " + name);
  }
  int frames = 0;
  cv::Mat image;
  while (capture.read(image)) {
    if (image.cols != kSize || image.rows != kSize) {
      return fail("a frame of the wrong size from " + name);
    }
    ++frames;
  }
  if (frames != kFrames) {
    return fail(name + " read " + std::to_string(frames) + " frames of " + std::to_string(kFrames));
  }
  std::cout << "video: " << frames << " frames read by " << capture.getBackendName() << '\n';
  return true;
}

bool video() {
  backends();
  {
    cv::VideoWriter writer("sample.avi", cv::CAP_OPENCV_MJPEG, cv::VideoWriter::fourcc('M', 'J', 'P', 'G'), kFps,
                           cv::Size(kSize, kSize));
    if (!writer.isOpened()) {
      return fail("the video not written");
    }
    for (int i = 0; i < kFrames; ++i) {
      writer.write(frame(i));
    }
  }
  if (!read(cv::CAP_ANY, "any backend")) {
    return false;
  }
  if (!ffmpegExpected()) {
    return true;
  }
  if (!cv::videoio_registry::hasBackend(cv::CAP_FFMPEG)) {
    return fail("no FFmpeg backend");
  }
  return read(cv::CAP_FFMPEG, "FFmpeg");
}

} // namespace

int main() {
  std::cout << "OpenCV " << CV_VERSION << '\n';
  if (!images() || !video()) {
    return 1;
  }
  std::cout << "opencv sample: passed\n";
  return 0;
}
