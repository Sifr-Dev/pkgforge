class Cmakeapp < Formula
  desc "Convert images between formats"
  homepage "https://example.org/cmakeapp"
  url "https://example.org/cmakeapp/archive/3.0.1.tar.gz"
  sha256 "0000000000000000000000000000000000000000000000000000000000000000"
  license "MIT"

  depends_on "cmake" => :build
  depends_on "zlib" => :build

  def install
    system "cmake", "-S", ".", "-B", "build", *std_cmake_args
    system "cmake", "--build", "build"
    system "cmake", "--install", "build"
  end

  test do
    assert_predicate bin/"cmakeapp", :exist?
  end
end
